"""Compile byte-conditioned control transitions into independent int8 logit heads."""

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from model import OPS, SHAPE


@dataclass
class Instruction:
    op: str
    arg: object
    dest: object
    cases: dict


class Program:
    def __init__(self):
        self.code, self.labels, self.regs = [], {}, {}
        self.strings = {}

    def label(self, name):
        if name in self.labels:
            raise ValueError(f"Duplicate label {name}")
        self.labels[name] = len(self.code)

    def emit(self, op="NOP", arg=0, dest=None, cases=None):
        self.code.append(Instruction(op, arg, dest, cases or {}))

    def reg(self, name):
        if name not in self.regs:
            self.regs[name] = len(self.regs)
        return self.regs[name]

    def load(self, name):
        self.emit("LOAD", self.reg(name))

    def store(self, name):
        self.emit("STORE", self.reg(name))

    def jump(self, dest):
        self.emit(dest=dest)

    def call(self, dest):
        self.emit("CALL", dest=dest)

    def ret(self):
        self.emit("RET")

    def clear(self, name):
        self.emit("EMPTY")
        self.store(name)

    def push(self, x):
        self.emit("PUSH", x)

    def branch(self, cases, default=None):
        self.emit(
            "DROP", dest=default, cases={x: ("DROP", 0, y) for x, y in cases.items()}
        )

    def test(self, name, yes, no):
        self.load(name)
        self.emit("TRUTH")
        self.branch({1: yes}, no)

    def literal(self, value):
        self.call(self.strings.setdefault(value, "str." + str(len(self.strings))))

    def emit_strings(self):
        for value, name in self.strings.items():
            self.label(name)
            self.emit("EMPTY")
            for b in value.encode():
                self.emit("APPENDI", b)
            self.ret()

    def resolve(self, state, op, arg, dest):
        if op in ("RET", "HALT"):
            dest = 0
        elif dest is None:
            dest = state + 1
        elif isinstance(dest, str):
            dest = self.labels[dest]
        if not 0 <= dest < SHAPE[0]:
            raise ValueError((state, dest))
        if arg != "byte" and not (isinstance(arg, int) and 0 <= arg < 256):
            raise ValueError(arg)
        return dest, arg, OPS.index(op)

    def encode(self, output):
        if len(self.code) != SHAPE[0] or len(self.regs) > 256:
            raise ValueError((len(self.code), len(self.regs)))
        path = Path(output)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
        try:
            w = np.lib.format.open_memmap(tmp, mode="w+", dtype=np.int8, shape=SHAPE)
            symbols = np.arange(256)
            for state, ins in enumerate(self.code):
                address, literal, opcode = self.resolve(
                    state, ins.op, ins.arg, ins.dest
                )
                addresses, literals, opcodes = (
                    np.full(256, address),
                    (symbols.copy() if literal == "byte" else np.full(256, literal)),
                    np.full(256, opcode),
                )
                for b, action in ins.cases.items():
                    address, literal, opcode = self.resolve(state, *action)
                    addresses[b] = address
                    literals[b] = b if literal == "byte" else literal
                    opcodes[b] = opcode
                row = w[state]
                row[:] = -1
                for j, shift in enumerate((12, 8, 4, 0)):
                    row[symbols, 16 * j + ((addresses >> shift) & 15)] = 1
                row[symbols, 64 + (literals >> 4)] = 1
                row[symbols, 80 + (literals & 15)] = 1
                row[symbols, 96 + opcodes] = 1
            w.flush()
            del w
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
