"""Compile phrasing for commands, written numbers, and user-supplied facts."""

SMALL = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
]
TENS = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
NUMBERS = {
    **{s: i for i, s in enumerate(SMALL)},
    **{s: i * 10 for i, s in enumerate(TENS, 2)},
}


def emit_number_words(p):
    # A lexical trie returns the numeric value in a byte, or 255 for no match.
    nodes, values = [{}], [255]
    for word, value in NUMBERS.items():
        node = 0
        for b in word.encode():
            if b not in nodes[node]:
                nodes[node][b] = len(nodes)
                nodes.append({})
                values.append(255)
            node = nodes[node][b]
        values[node] = value
    p.label("word.value")
    p.emit("OPEN")
    p.emit("READ")
    base = len(p.code)
    for edges, value in zip(nodes, values):
        cases = {b: ("NEXT", 0, base + n) for b, n in edges.items()}
        cases[0] = ("MAP", value, "word.return")
        p.emit("MAP", 255, "word.return", cases)
    p.label("word.return")
    p.ret()

    p.label("word.atom")
    p.call("take")
    p.call("word.value")
    p.emit(
        "NOP",
        dest="word.encode",
        cases={v: ("NOP", 0, "word.tens") for v in range(20, 100, 10)},
    )
    p.label("word.tens")
    p.store("word.tens")
    p.call("peek")
    p.emit("DUP")
    p.emit("TRUTH")
    p.branch({1: "word.look"}, "word.nopeek")
    p.label("word.nopeek")
    p.emit("DROP")
    p.jump("word.alone")
    p.label("word.look")
    p.call("word.value")
    p.emit(
        "DROP",
        dest="word.alone",
        cases={v: ("NOP", 0, "word.combine") for v in range(1, 10)},
    )
    p.label("word.combine")
    p.store("word.unit")
    p.call("take")
    p.emit("DROP")
    p.load("word.tens")
    p.emit(
        "DROP",
        dest="error",
        cases={v: ("DROP", 0, "word.plus." + str(v)) for v in range(20, 100, 10)},
    )
    for tens in range(20, 100, 10):
        p.label("word.plus." + str(tens))
        p.load("word.unit")
        p.emit(
            "MAP",
            dest="error",
            cases={v: ("MAP", tens + v, "word.encode") for v in range(1, 10)},
        )
    p.label("word.alone")
    p.load("word.tens")
    p.label("word.encode")
    p.emit(
        "DROP",
        dest="error",
        cases={v: ("DROP", 0, "word.digits." + str(v)) for v in range(100)},
    )
    for v in range(100):
        p.label("word.digits." + str(v))
        p.push(0)
        p.emit("EMPTY")
        if v:
            p.emit("APPENDI", v % 10)
        if v >= 10:
            p.emit("APPENDI", v // 10)
        p.emit("PAIR")
        p.call("r.int")
        p.ret()


def emit_commands(p):
    for op, sep, symbol, reverse in (
        ("add", "and", "+", False),
        ("subtract", "from", "-", True),
        ("multiply", "by", "*", False),
        ("divide", "by", "/", False),
    ):
        tag = "command." + op
        p.label(tag)
        p.call("take")
        p.emit("DROP")
        p.clear("command.left")
        p.label(tag + ".loop")
        p.test("q", tag + ".read", "error")
        p.label(tag + ".read")
        p.call("take")
        p.emit("DUP")
        p.literal(sep)
        p.emit("EQ")
        p.branch({1: tag + ".split"}, tag + ".append")
        p.label(tag + ".append")
        p.load("command.left")
        p.emit("SWAP")
        p.emit("APPEND")
        p.store("command.left")
        p.jump(tag + ".loop")
        p.label(tag + ".split")
        p.emit("DROP")
        # Parse each operand through the same expression grammar, with a single
        # optional terminal question mark or period on the second operand.
        p.load("q")
        p.store("command.right")
        p.load("command.left")
        p.store("q")
        p.call("expr")
        p.test("q", "error", tag + ".rhs")
        p.label(tag + ".rhs")
        p.load("command.right")
        p.store("q")
        p.call("expr")
        if reverse:
            p.emit("SWAP")
        p.call({"+": "rplus", "-": "rminus", "*": "rtimes", "/": "rdivide"}[symbol])
        p.jump("calc.finish")


def emit_facts(p):
    # Facts live in session activations. Keys and values are sequences of words.
    def append(reg):
        p.load(reg)
        p.emit("SWAP")
        p.emit("APPEND")
        p.store(reg)

    p.label("fact.learn")
    p.call("take")
    p.emit("DROP")
    p.call("peek")
    p.literal("that")
    p.emit("EQ")
    p.branch({1: "fact.that"}, "fact.key")
    p.label("fact.that")
    p.call("take")
    p.emit("DROP")
    p.label("fact.key")
    p.clear("fact.k")
    p.label("fact.keyloop")
    p.test("q", "fact.word", "fact.format")
    p.label("fact.word")
    p.call("take")
    p.emit("DUP")
    p.literal("is")
    p.emit("EQ")
    p.branch({1: "fact.split"}, "fact.appendkey")
    p.label("fact.appendkey")
    append("fact.k")
    p.jump("fact.keyloop")
    p.label("fact.split")
    p.emit("DROP")
    p.test("fact.k", "fact.value", "fact.format")
    p.label("fact.value")
    p.call("fact.rest")
    p.store("fact.v")
    p.test("fact.v", "fact.store", "fact.format")
    p.label("fact.store")
    p.load("fact.k")
    p.load("fact.v")
    p.emit("PAIR")
    append("facts")
    p.literal("I'll remember that.")
    p.call("say")
    p.emit("HALT")
    p.label("fact.rest")
    p.clear("fact.words")
    p.label("fact.restloop")
    p.test("q", "fact.read", "fact.done")
    p.label("fact.read")
    p.call("take")
    p.store("fact.w")
    for i, punct in enumerate((".", "?", "!")):
        nxt = f"fact.punct.{i}"
        p.load("fact.w")
        p.literal(punct)
        p.emit("EQ")
        p.branch({1: "fact.restloop"}, nxt)
        p.label(nxt)
    p.load("fact.w")
    append("fact.words")
    p.jump("fact.restloop")
    p.label("fact.done")
    p.load("fact.words")
    p.ret()
    p.label("fact.recall")
    p.call("fact.rest")
    p.store("fact.k")
    p.load("facts")
    p.store("fact.pending")
    p.label("fact.search")
    p.test("fact.pending", "fact.entry", "fallback")
    p.label("fact.entry")
    p.load("fact.pending")
    p.emit("UNSNOC")
    p.emit("SWAP")
    p.store("fact.pending")
    p.emit("UNPAIR")
    p.store("fact.v")
    p.load("fact.k")
    p.emit("EQ")
    p.branch({1: "fact.print"}, "fact.search")
    p.label("fact.print")
    p.load("fact.v")
    p.emit("UNCONS")
    p.emit("SWAP")
    p.store("fact.v")
    p.call("say")
    p.test("fact.v", "fact.space", "fact.period")
    p.label("fact.space")
    p.emit("EMIT", 32)
    p.jump("fact.print")
    p.label("fact.period")
    p.emit("EMIT", 46)
    p.emit("HALT")
    p.label("fact.format")
    p.literal("Try 'Remember that the access code is blue comet.'")
    p.call("say")
    p.emit("HALT")
