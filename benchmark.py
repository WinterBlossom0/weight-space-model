"""Run full, offline, generated-answer MMLU and MMLU-Pro evaluations."""

import argparse
import csv
import gzip
import hashlib
import json
import re
from collections import Counter, defaultdict
from multiprocessing import get_context
from pathlib import Path
from string import ascii_uppercase

from pyarrow import ipc

from model import DEFAULT_WEIGHTS, Model

# Dataset name, config, pinned HF revision, test size, number of subjects, demo split.
DATASETS = {
    "mmlu": (
        "cais/mmlu",
        "all",
        "c30699e8356da336a370243923dbaf21066bb9fe",
        14042,
        57,
        "dev",
    ),
    "mmlu-pro": (
        "TIGER-Lab/MMLU-Pro",
        "default",
        "b189ec765aa7ed75c8acfea42df31fdae71f97be",
        12032,
        14,
        "validation",
    ),
}
LETTERS = ascii_uppercase[:10]
ANSWER = re.compile(
    r"(?:\b(?:final\s+)?answer\s*(?:is\s*|:\s*))?\(?([A-J])\)?[.!]?", re.IGNORECASE
)
FINAL = re.compile(
    r"\b(?:final\s+)?answer\s*(?:is\s*|:\s*)\(?([A-J])\)?[.!]?\s*$", re.IGNORECASE
)


def load_rows(name, cache, download):
    repo, config, revision, expected, subjects, demo_split = DATASETS[name]
    if download:
        from datasets import load_dataset

        def read(split):
            return load_dataset(
                repo, config, revision=revision, split=split, cache_dir=str(cache)
            ).to_list()
    else:
        source = (
            cache
            / repo.replace("/", "___").replace("MMLU-Pro", "mmlu-pro")
            / config
            / "0.0.0"
            / revision
        )

        def read(split):
            path = source / f"{name}-{split}.arrow"
            if not path.is_file():
                raise FileNotFoundError(
                    f"Missing pinned split at {path}. Use --download to populate the cache."
                )
            with path.open("rb") as f:
                return ipc.open_stream(f).read_all().to_pylist()

    test, demo = read("test"), read(demo_split)
    if len(test) != expected or len(demo) != 5 * subjects:
        raise ValueError(f"Unexpected split sizes for {name}: {len(test)}, {len(demo)}")
    return test, demo


def fields(row, name):
    if name == "mmlu":
        subject, options, key = row["subject"], row["choices"], row["answer"]
    else:
        subject = row["category"]
        opts = row["options"]
        key = row["answer_index"]
        if row["answer"] != LETTERS[key] or opts[key] == "N/A":
            raise ValueError("Invalid annotated MMLU-Pro key")
        # Validation pads some shorter choice lists at the end.
        options = [s for s in opts if s != "N/A"]
        if options != opts[: len(options)]:
            raise ValueError("Found non-trailing padding")
    if not 0 <= key < len(options) <= len(LETTERS):
        raise ValueError("Invalid choices")
    return subject, options, LETTERS[key]


def question_block(question, options):
    return "\n".join([question, *(f"{LETTERS[i]}. {s}" for i, s in enumerate(options))])


def five_shot_block(name, question, options, solution=None):
    if name == "mmlu":
        return (
            question_block(question, options)
            + "\nAnswer:"
            + (" " + solution if solution is not None else "")
        )
    choices = "\n".join(f"{LETTERS[i]}. {s}" for i, s in enumerate(options))
    answer = (
        "Answer: Let's think step by step."
        if solution is None
        else solution.removeprefix("A: ").removeprefix("Answer: ")
    )
    if solution is not None:
        answer = "Answer: " + answer
    return f"Question:\n{question}\nOptions:\n{choices}\n{answer}"


def prefixes(name, demos):
    examples = defaultdict(list)
    for row in demos:
        subject, options, key = fields(row, name)
        solution = key if name == "mmlu" else row["cot_content"].strip()
        examples[subject].append(
            five_shot_block(name, row["question"], options, solution)
        )
    if len(examples) != DATASETS[name][4] or any(
        len(rows) != 5 for rows in examples.values()
    ):
        raise ValueError("Expected five examples per subject")
    result = {}
    for subject, rows in examples.items():
        title = subject.replace("_", " ")
        if name == "mmlu":
            intro = f"The following are multiple choice questions (with answers) about {title}."
        else:
            intro = f'The following are multiple choice questions (with answers) about {title}. Think step by step and then output the answer in the format of "The answer is (X)" at the end.'
        result[subject] = intro + "\n\n" + "\n\n".join(rows) + "\n\n"
    return result


def selected(reply, options):
    text = reply.strip()
    match = ANSWER.fullmatch(text) or FINAL.search(text)
    if match and match[1].upper() in LETTERS[: len(options)]:
        return match[1].upper()
    same = [
        i
        for i, option in enumerate(options)
        if option.strip().casefold() == text.casefold()
    ]
    return LETTERS[same[0]] if len(same) == 1 else ""


def initialize(path, prefixes_by_subject):
    global MODEL, PREFIXES
    MODEL = Model(path)
    PREFIXES = prefixes_by_subject


def evaluate(task):
    name, index, question_id, subject, question, options, gold = task
    prompts = [
        question_block(question, options)
        + "\nAnswer with the letter of the correct option.",
        PREFIXES[subject] + five_shot_block(name, question, options),
    ]
    records = []
    for shots, prompt in zip((0, 5), prompts, strict=True):
        reply = prediction = ""
        size = len(prompt.encode("utf-8"))
        try:
            reply = MODEL.session().reply(prompt)
        except ValueError as exc:
            if str(exc) == "Maximum prompt length is 4096 UTF-8 bytes":
                status = "over_context"
            elif str(exc) == "NUL is reserved for end of input":
                status = "invalid_input"
            else:
                raise
        except RuntimeError as exc:
            if not str(exc).startswith("Generation exceeded "):
                raise
            status = "step_limit"
        else:
            prediction = selected(reply, options)
            status = (
                "correct"
                if prediction == gold
                else "incorrect_choice"
                if prediction
                else "no_choice"
            )
        records.append(
            (
                name,
                shots,
                index,
                question_id,
                subject,
                len(options),
                size,
                gold,
                prediction,
                status,
                reply,
            )
        )
    return records


def score(counter):
    total = counter.total()
    correct = counter["correct"]
    valid = correct + counter["incorrect_choice"]
    return {
        "total": total,
        "correct": correct,
        "valid_choices": valid,
        "no_choice": counter["no_choice"],
        "over_context": counter["over_context"],
        "invalid_input": counter["invalid_input"],
        "step_limit": counter["step_limit"],
        "accuracy": correct / total,
    }


def tasks(name, test):
    for index, row in enumerate(test):
        subject, options, key = fields(row, name)
        yield (
            name,
            index,
            row.get("question_id", ""),
            subject,
            row["question"],
            options,
            key,
        )


def run(args):
    dest = args.output
    dest.mkdir(parents=True, exist_ok=True)
    with args.weights.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    report = {
        "checkpoint_sha256": digest,
        "protocol": "fresh-session greedy generation; zero-shot question-first and fixed five-shot by subject; all test items in denominator",
        "datasets": {},
    }
    with gzip.open(
        dest / "predictions.csv.gz", "wt", encoding="utf-8", newline=""
    ) as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "benchmark",
                "shots",
                "test_index",
                "source_id",
                "subject",
                "choices",
                "prompt_bytes",
                "gold",
                "prediction",
                "status",
                "model_reply",
            ]
        )
        for name, (
            repo,
            config,
            revision,
            expected,
            subjects,
            demo_split,
        ) in DATASETS.items():
            test, demo = load_rows(name, args.cache, args.download)
            by_subject = prefixes(name, demo)
            overall = defaultdict(Counter)
            groups = defaultdict(lambda: defaultdict(Counter))
            with get_context("spawn").Pool(
                args.workers,
                initializer=initialize,
                initargs=(args.weights, by_subject),
            ) as pool:
                for count, records in enumerate(
                    pool.imap(evaluate, tasks(name, test), chunksize=12), 1
                ):
                    writer.writerows(records)
                    for record in records:
                        shots, subject, status = record[1], record[4], record[9]
                        overall[shots][status] += 1
                        groups[shots][subject][status] += 1
                    if count % 2000 == 0:
                        print(
                            f"{name}: {count:,}/{expected:,} questions, both protocols",
                            flush=True,
                        )
            runs = {}
            for shots in (0, 5):
                if overall[shots].total() != expected or len(groups[shots]) != subjects:
                    raise RuntimeError("Incomplete evaluation")
                runs[str(shots)] = {
                    **score(overall[shots]),
                    "subjects": {s: score(c) for s, c in sorted(groups[shots].items())},
                }
                print(f"{name} {shots}-shot: {score(overall[shots])}", flush=True)
            report["datasets"][name] = {
                "source": repo,
                "config": config,
                "revision": revision,
                "test_split": "test",
                "five_shot_split": demo_split,
                "runs": runs,
            }
    (dest / "summary.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS)
    parser.add_argument(
        "--cache", type=Path, default=Path.home() / ".cache/huggingface/datasets"
    )
    parser.add_argument("--output", type=Path, default=Path("benchmarks"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download the pinned splits with Hugging Face datasets if needed",
    )
    run(parser.parse_args())
