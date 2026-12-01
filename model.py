"""Inference for a quantized, hard-routed autoregressive byte model."""

from pathlib import Path

import numpy as np

SHAPE = (31_250, 256, 125)
HEADS = (16, 16, 16, 16, 16, 16, 29)
OPS = [
    "NOP",
    "PUSH",
    "MAP",
    "DROP",
    "DUP",
    "SWAP",
    "LOAD",
    "STORE",
    "EMPTY",
    "APPEND",
    "CAT",
    "UNCONS",
    "UNSNOC",
    "EQ",
    "HAS",
    "EMIT",
    "OPEN",
    "READ",
    "NEXT",
    "CALL",
    "RET",
    "HALT",
    "INPUT",
    "REVERSE",
    "TRUTH",
    "PAIR",
    "UNPAIR",
    "OVER",
    "APPENDI",
]
DEFAULT_WEIGHTS = Path(__file__).with_name("model.npy")


class Model:
    def __init__(self, path=DEFAULT_WEIGHTS):
        self.weights = np.load(path, mmap_mode="r", allow_pickle=False)
        if self.weights.shape != SHAPE or self.weights.dtype != np.int8:
            raise ValueError(f"Expected signed int8 weights with shape {SHAPE}")
        self.cache = {}

    def action(self, state, observed):
        key = state, observed
        if key not in self.cache:
            w = self.weights[key]
            n = w[:96].reshape(6, 16).argmax(axis=1).tolist()
            dest = (n[0] << 12) | (n[1] << 8) | (n[2] << 4) | n[3]
            self.cache[key] = (OPS[int(w[96:].argmax())], dest, 16 * n[4] + n[5])
        return self.cache[key]

    def session(self):
        return Session(self)


class Session:
    def __init__(self, model):
        self.model = model
        self.memory = [()] * 256

    def generate(self, prompt, max_steps=2_000_000):
        """Yield greedy output bytes. Commit dialogue memory after a completed turn."""
        data = tuple(prompt.encode("utf-8"))
        if 0 in data:
            raise ValueError("NUL is reserved for end of input")
        if len(data) > 4096:
            raise ValueError("Maximum prompt length is 4096 UTF-8 bytes")
        memory = self.memory.copy()
        stack, calls, cursor = [], [], iter(())
        state = 0
        for _ in range(max_steps):
            top = stack[-1] if stack else 0
            op, dest, literal = self.model.action(
                state, top if isinstance(top, int) else 0
            )
            if op == "PUSH":
                stack.append(literal)
            elif op == "MAP":
                stack[-1] = literal
            elif op == "DROP":
                stack.pop()
            elif op == "DUP":
                stack.append(top)
            elif op == "SWAP":
                stack[-2:] = stack[-1], stack[-2]
            elif op == "LOAD":
                stack.append(memory[literal])
            elif op == "STORE":
                memory[literal] = stack.pop()
            elif op == "EMPTY":
                stack.append(())
            elif op == "APPEND":
                item = stack.pop()
                stack[-1] += (item,)
            elif op == "CAT":
                stack[-2:] = [stack[-2] + stack[-1]]
            elif op == "UNCONS":
                seq = stack.pop()
                stack.extend((seq[1:], seq[0] if seq else 0))
            elif op == "UNSNOC":
                seq = stack.pop()
                stack.extend((seq[:-1], seq[-1] if seq else 0))
            elif op == "EQ":
                b = stack.pop()
                stack[-1] = int(stack[-1] == b)
            elif op == "HAS":
                item = stack.pop()
                stack[-1] = int(item in stack[-1])
            elif op == "EMIT":
                yield literal
            elif op == "OPEN":
                cursor = iter(stack.pop())
            elif op == "READ":
                stack.append(next(cursor, 0))
            elif op == "NEXT":
                stack[-1] = next(cursor, 0)
            elif op == "CALL":
                calls.append(state + 1)
            elif op == "RET":
                dest = calls.pop()
            elif op == "HALT":
                self.memory = memory
                return
            elif op == "INPUT":
                stack.append(data)
            elif op == "REVERSE":
                stack[-1] = top[::-1]
            elif op == "TRUTH":
                stack[-1] = int(bool(top))
            elif op == "PAIR":
                b = stack.pop()
                stack[-1] = (stack[-1], b)
            elif op == "UNPAIR":
                stack.extend(stack.pop())
            elif op == "OVER":
                stack.append(stack[-2])
            elif op == "APPENDI":
                stack[-1] += (literal,)
            state = dest
        raise RuntimeError(f"Generation exceeded {max_steps:,} controller steps")

    def reply(self, prompt):
        return bytes(self.generate(prompt)).decode("utf-8")
