# A billion directly programmed weights

This repository contains a working text generator with exactly **1,000,000,000 signed int8 weights**. An offline compiler writes the checkpoint from explicit algorithms, dialogue, and facts. The build uses no training, pretrained weights, corpus fitting, or network access.

The model computes arithmetic on new operands, derives consequences from rules supplied in a prompt, and maintains a small dialogue memory. Its conversational coverage is limited to the language programmed into it. Open-domain assistant competence remains outside the demonstrated capabilities.

## Run it

Use Python 3.11 or newer with NumPy. The repository includes the exact CPU checkpoint as a gzip archive. Unpack it once after cloning, then start an interactive session.

```sh
gzip -dk model.npy.gz
python chat.py
```

For a single turn, pass the prompt as one argument.

```sh
python chat.py 'What is (12.5 - 1/2) * seven?'
# 84
```

| Prompt | Generated reply |
| --- | --- |
| `1/3 + 1/6` | `0.5` |
| `subtract seventy from ninety-three` | `23` |
| `If it rains then tiles get wet. If tiles get wet then walk slowly. Given it rains. Is walk slowly true?` | `Yes. it rains -> tiles get wet -> walk slowly.` |
| `If a then b. Given b. Is a true?` | `That does not follow from the stated rules.` |
| `Remember that the telescope label is violet comet.` | `I'll remember that.` |
| `What is the telescope label?` in the same session | `violet comet.` |

A new CLI process starts a new session. In Python, use `Model().session()` to create one. Its `reply(prompt)` method returns text, and `generate(prompt)` streams bytes. Session memory commits when generation completes.

## What the checkpoint encodes

The architecture is a hard-routed recurrent transducer. Each step reads one row of a dense weight tensor using the current control state and an observed byte. Seven categorical output heads select the next control address, an operand byte, and an operation by argmax. An emit operation produces one UTF-8 byte. Stacks, sequence memory, equality, and indexed reads and writes are generic runtime primitives.

| Dimension | Size | Purpose |
| --- | ---: | --- |
| Control states | 31,250 | Program locations for tokenization, arithmetic, proof search, dialogue, and output |
| Observations | 256 | Values of one byte |
| Scores per row | 125 | Four 16-way address heads, two 16-way operand heads, one 29-way operation head |

The product is exactly one billion. The tensor payload occupies 1,000,000,000 bytes. The NumPy file adds a 128-byte header. Each head has one score of +1 and all competing scores are −1. Many control rows repeat the same decision across input bytes. The dense parameter count therefore includes substantial redundancy. The program has a much shorter description than its checkpoint, and the count alone says little about language ability.

Only the decoder in `model.py` and `model.npy` are needed by the CLI. The checkpoint chooses tokenization, decimal carries and borrows, expression precedence, graph traversal, and output text. The decoder has no calculator, proof engine, or answer templates. You can inspect how each behavior is compiled in `build.py`, `arithmetic.py`, `rational.py`, `reasoning.py`, `language.py`, and `dialogue.py`.

## Supported inputs

- **Arithmetic** supports signed integers, decimals, fractions, nested parentheses, `+`, `-`, `*`, `/`, and integer remainder `%`. It computes exact rationals. Terminating answers of up to 16 decimal places are printed as decimals. Longer and recurring expansions are printed as reduced fractions. The remainder has the dividend's sign. English number words cover zero through ninety-nine. Commands include “subtract X from Y” and “divide X by Y.” In a later turn, `it` can refer to the last result.
- **Reasoning** supports positive class-inclusion chains such as “All owls are birds” and positive single-premise rules such as “If the bell rings then class starts.” Queries use either vocabulary within one message. A breadth-first traversal produces a shortest chain or reports that the conclusion does not follow. Class queries use a single-token subject. Negation, quantifier alternation, and implicit world knowledge require additional semantics.
- **Dialogue** includes 2,016 recognized phrasings, 42 explanatory topics, and 15 general dialogue groups. A follow-up such as “tell me more” retrieves the prior topic's continuation. The model also stores names, favorite colors, and explicit key/value statements in session memory. A fact provided during chat changes session activations only.
- Each prompt can contain up to 4,096 UTF-8 bytes. NUL is reserved as an end marker. The default generation budget is two million internal steps per turn. Long computations can reach this limit. Unsupported questions typically elicit a fallback, and unfamiliar phrasing can be misinterpreted.

## Build and verify

```sh
python build.py --output /tmp/rebuilt-model.npy
python verify.py
```

The default build destination is `model.npy` beside the source. The builder uses a temporary file and replaces the destination after emitting the full tensor. A fresh rebuild was compared byte for byte with the included checkpoint.

The verification script checks every head in all 8,000,000 state–byte rows and runs **426 checks** against the saved model. They cover 299 arithmetic cases, 103 reasoning cases, 18 dialogue and session checks, and six weight-intervention checks. The generated cases use a fixed seed. Arithmetic is compared with Python's independent exact-rational implementation, and graph proofs are checked against the input edges and an independent shortest-path calculation. These checks measure the programmed domains.

The interventions run on private, copy-on-write mappings. In one, changing the winning output nibble makes `3 + 4` emit `8`. In another, changing a carry destination makes `9 + 1` emit `0` while `9 + 2` still emits `11`.

Checkpoint SHA-256 is `9106136dd6d3fb693e73dd264e7e61c6a5c66c0a999f35ae95c525795d83567f`.


## MMLU and MMLU-Pro

The checkpoint scored **0.00%** on both full test splits with zero-shot and fixed five-shot generated answers. It returned no valid choice on any prompt that fit. The zero-shot context limit affected five MMLU questions and two MMLU-Pro questions. The evaluation includes every test question in the denominator. [Benchmark results and reproduction instructions](benchmarks/README.md)
