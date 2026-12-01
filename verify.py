"""Offline checkpoint audit and deterministic behavioral evaluation."""

import argparse
import hashlib
import math
from collections import deque
from fractions import Fraction
from itertools import pairwise
from random import Random

import numpy as np

from model import DEFAULT_WEIGHTS, HEADS, Model


def audit(model):
    w = model.weights
    assert w.size == 1_000_000_000 and w.nbytes == w.size
    for first in range(0, len(w), 128):
        chunk = w[first : first + 128]
        assert np.all((chunk == -1) | (chunk == 1))
        start = 0
        for size in HEADS:
            scores = chunk[..., start : start + size]
            assert np.all(np.count_nonzero(scores == 1, axis=-1) == 1)
            start += size


def arithmetic_tests(model, rng):
    s = model.session()
    checks = 0

    def check(prompt, expected):
        nonlocal checks
        actual = s.reply(prompt)
        assert Fraction(actual) == expected, (prompt, actual, expected)
        checks += 1

    for _ in range(160):
        a, b, c = (rng.randint(-9999, 9999) for _ in range(3))
        op = rng.choice(["+", "-", "*", "/", "%"])
        if op in ("/", "%") and b == 0:
            b = 1
        if op == "%":
            rem = abs(a) % abs(b)
            answer = -rem if a < 0 else rem
        elif op == "/":
            answer = Fraction(a, b)
        elif op == "*":
            answer = a * b
        elif op == "+":
            answer = a + b
        else:
            answer = a - b
        check(f"({a} {op} {b}) + {c}", answer + c)
    for _ in range(64):
        a, b, c, d = (rng.randint(1, 80) for _ in range(4))
        check(f"-{a}/{b} + {c}/{d}", Fraction(-a, b) + Fraction(c, d))
    for _ in range(40):
        a, b = (rng.randint(0, 3000) for _ in range(2))
        left = f"{a // 100}.{a % 100:02}"
        right = f"{b // 100}.{b % 100:02}"
        check(f"({left} - {right}) * 0.125", Fraction(a - b, 800))
    for text, expected in [
        ("12345678901234567890123456789 * 999", 12345678901234567890123456789 * 999),
        ("9" * 70 + " + 1", 10**70),
        ("1" + "0" * 70 + " - 1", 10**70 - 1),
        ("2 + 3 * 4", 14),
        ("-(2 + 3) * -4", 20),
        ("0/215", 0),
        ("3/(-6)", Fraction(-1, 2)),
        ("one plus sixteen", 17),
        ("what is twenty-one plus twenty-two?", 43),
        ("twenty - one", 19),
        ("multiply six by ninety nine", 594),
        ("divide 13 by 5", Fraction(13, 5)),
        ("subtract 93 from 7", -86),
        ("How much is 9 divided by four?", Fraction(9, 4)),
        ("7 multiplied by 4", 28),
        (".125 + .875", 1),
        ("what is it times eight?", 8),
        ("0003.100 - .1", 3),
        ("1 / 65536", Fraction(1, 65536)),
        ("1 / 131072", Fraction(1, 131072)),
    ]:
        check(text, expected)
    for prompt, expected in [
        ("7 / 2", "3.5"),
        ("1/3", "1/3"),
        ("0.1 + 0.2", "0.3"),
        ("1/0", "Division by zero is undefined."),
        ("2%0", "Division by zero is undefined."),
        ("1.2 % 2", "Remainder requires integer operands."),
    ]:
        assert s.reply(prompt) == expected, prompt
        checks += 1
    for prompt in (
        "12 +",
        "2**3",
        "1.1.1",
        "(2+3",
        "2 + abc",
        "123 extra text",
        "1 2",
        "( )",
        ".",
    ):
        assert "parse" in s.reply(prompt), prompt
        checks += 1
    return checks


def graph_tests(model, rng):
    s = model.session()
    checks = 0
    positive = 0
    for _ in range(100):
        names = [f"w{rng.randrange(10**12)}" for _ in range(7)]
        edges = list({(rng.choice(names), rng.choice(names)) for _ in range(12)})
        # Sort before seeded shuffling for reproducibility across Python processes.
        edges.sort()
        rng.shuffle(edges)
        x, y = rng.sample(names, 2)
        prompt = " ".join(f"All {a} are {b}." for a, b in edges) + f" Are all {x} {y}?"
        answer = s.reply(prompt)
        todo = deque([(x, 0)])
        distances = {x: 0}
        while todo:
            node, dist = todo.popleft()
            for a, b in edges:
                if a == node and b not in distances:
                    distances[b] = dist + 1
                    todo.append((b, dist + 1))
        if y in distances:
            positive += 1
            assert answer.startswith("Yes. ") and answer.endswith("."), answer
            proof = answer[5:-1].split(" -> ")
            assert (
                proof[0] == x and proof[-1] == y and len(proof) - 1 == distances[y]
            ), (prompt, answer)
            assert all(pair in edges for pair in pairwise(proof)), answer
        else:
            assert answer == "That does not follow from the stated rules.", (
                prompt,
                answer,
            )
        checks += 1
    assert 0 < positive < checks
    cases = [
        (
            "If it rains then tiles get wet. If tiles get wet then walk slowly. Given it rains. Is walk slowly true?",
            "Yes. it rains -> tiles get wet -> walk slowly.",
        ),
        (
            "If a then b. Given b. Is a true?",
            "That does not follow from the stated rules.",
        ),
        ("Given x. All cars are vehicles. Are bikes x?", "Try rules like"),
    ]
    for prompt, result in cases:
        assert s.reply(prompt).startswith(result), prompt
        checks += 1
    return checks


def dialogue_tests(model):
    s = model.session()
    checks = 0
    for prompt, fragment in [
        ("HELLO!", "Hello!"),
        ("my name is Zora", "Zora"),
        ("what's my name?", "Your name is Zora."),
        ("my favorite color is teal", "teal"),
        ("what is my favorite color?", "teal"),
        ("explain gravity", "mass"),
        ("tell me more", "orbit"),
        ("Remember that the telescope label is violet comet.", "remember"),
        ("What is the telescope label?", "violet comet."),
        ("Remember that the telescope label is silver moth.", "remember"),
        ("What is the telescope label?", "silver moth."),
        ("remember that café is près du lac.", "remember"),
        ("what is café?", "près du lac."),
        ("write a short poem", "streetlamp"),
        ("xzqqvf", "don't know"),
    ]:
        assert fragment in s.reply(prompt), (prompt, fragment)
        checks += 1
    guess = model.session().reply("what's my name?")
    assert "What should I call you?" == guess
    try:
        s.reply("abc\0abc")
    except ValueError:
        pass
    else:
        raise AssertionError("missing NUL check")
    interrupted = s.generate("My name is Bob")
    next(interrupted)
    interrupted.close()
    assert "Zora" in s.reply("what's my name?")
    return checks + 3


def intervene(path):
    from build import compile_program

    p, _, _ = compile_program()
    # Alter one logit in a private view of the checkpoint. No generator code is
    # changed, and closing the view discards the modification.
    m = Model(path)
    m.weights = np.load(path, mmap_mode="c", allow_pickle=False)
    state = p.labels["calc.digit"] + 1
    assert m.action(state, 7)[::2] == ("EMIT", 55)
    m.weights[state, 7, 80 + 8] = 2
    m.cache.clear()
    s = m.session()
    assert s.reply("3 + 4") == "8"
    assert s.reply("3 + 3") == "6"
    assert Model(path).session().reply("3 + 4") == "7"
    original = Model(path)
    assert original.session().reply("9 + 1") == "10"
    matches = [
        state
        for (state, symbol), action in original.cache.items()
        if symbol == 1 and action == ("MAP", p.labels["add.carry1"], 0)
    ]
    assert len(matches) == 1
    (carry_state,) = matches
    destination = p.labels["add.carry0"]
    carry_model = Model(path)
    carry_model.weights = np.load(path, mmap_mode="c", allow_pickle=False)
    for head, shift in enumerate((12, 8, 4, 0)):
        new_nibble = (destination >> shift) & 15
        if new_nibble != (p.labels["add.carry1"] >> shift) & 15:
            carry_model.weights[carry_state, 1, head * 16 + new_nibble] = 2
    assert carry_model.session().reply("9 + 1") == "0"
    assert carry_model.session().reply("9 + 2") == "11"
    return 6


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", default=DEFAULT_WEIGHTS)
    args = parser.parse_args()
    model = Model(args.weights)
    rng = Random(42017)
    audit(model)
    checks = {
        "arithmetic": arithmetic_tests(model, rng),
        "reasoning": graph_tests(model, rng),
        "dialogue and session": dialogue_tests(model),
        "weight intervention": intervene(args.weights),
    }
    with open(args.weights, "rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    print(
        f"Checkpoint has {math.prod(model.weights.shape):,} int8 scalars. All seven heads have unique maxima in all 8,000,000 rows."
    )
    for group, count in checks.items():
        print(f"{group}: {count} passed")
    print(f"Total: {sum(checks.values())} passed\nSHA-256: {digest}")
