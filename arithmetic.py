"""Emit decimal algorithms and expression grammar into the controller."""

from itertools import count


def arithmetic(p):
    ids = count()

    def uniq():
        return f"arith.local.{next(ids)}"

    def seq(name):
        p.load(name)
        p.emit("UNCONS")
        p.emit("SWAP")
        p.store(name)

    def append(name):
        p.load(name)
        p.emit("SWAP")
        p.emit("APPEND")
        p.store(name)

    def const_reg(name, val):
        p.push(val)
        p.store(name)

    def route_byte(cases, default):
        p.branch({ord(k): v for k, v in cases.items()}, default)

    # Canonical magnitudes are little-endian digits. Zero is the empty tuple.
    p.label("trim")
    p.store("trim.x")
    p.label("trim.loop")
    p.test("trim.x", "trim.check", "trim.done")
    p.label("trim.check")
    p.load("trim.x")
    p.emit("UNSNOC")
    p.branch({0: "trim.pop"}, "trim.keep")
    p.label("trim.pop")
    p.store("trim.x")
    p.jump("trim.loop")
    p.label("trim.keep")
    p.emit("DROP")
    p.label("trim.done")
    p.load("trim.x")
    p.ret()

    # Compare magnitudes, returning 0 (less), 1 (equal) or 2 (greater).
    p.label("cmp")
    p.store("cmp.b")
    p.store("cmp.a")
    const_reg("cmp.last", 1)
    p.label("cmp.loop")
    p.test("cmp.a", "cmp.a1", "cmp.a0")
    p.label("cmp.a0")
    p.test("cmp.b", "cmp.less", "cmp.done")
    p.label("cmp.a1")
    p.test("cmp.b", "cmp.digits", "cmp.more")
    p.label("cmp.digits")
    seq("cmp.a")
    dests = [uniq() for _ in range(10)]
    p.branch(dict(enumerate(dests)), "error")
    for a, dst in enumerate(dests):
        p.label(dst)
        seq("cmp.b")
        p.branch(
            {
                b: ("cmp.update.less" if a < b else "cmp.update.more")
                for b in range(10)
                if a != b
            },
            "cmp.loop",
        )
    for name, v in (("less", 0), ("more", 2)):
        p.label("cmp.update." + name)
        const_reg("cmp.last", v)
        p.jump("cmp.loop")
        p.label("cmp." + name)
        p.push(v)
        p.ret()
    p.label("cmp.done")
    p.load("cmp.last")
    p.ret()

    for tag, factor in (("add", 1), ("sub", -1)):
        p.label("u" + tag)
        p.store("digit.b")
        p.store("digit.a")
        p.clear("digit.out")
        const_reg("digit.c", 0)
        loop, step, done = (tag + s for s in (".loop", ".step", ".done"))
        p.label(loop)
        p.test("digit.a", step, tag + ".testb")
        p.label(tag + ".testb")
        p.test("digit.b", step, done)
        p.label(step)
        p.load("digit.c")
        carries = [uniq(), uniq()]
        p.branch(dict(enumerate(carries)), "error")
        for c, carry in enumerate(carries):
            p.label(carry)
            seq("digit.a")
            lefts = [uniq() for _ in range(10)]
            p.branch(dict(enumerate(lefts)), "error")
            for a, left in enumerate(lefts):
                p.label(left)
                seq("digit.b")
                cases = {}
                for b in range(10):
                    n = a + b + c if factor == 1 else a - b - c
                    cases[b] = (
                        "MAP",
                        n % 10,
                        tag + ".carry" + str(int(n >= 10 or n < 0)),
                    )
                p.emit("NOP", dest="error", cases=cases)
        for c in (0, 1):
            p.label(tag + ".carry" + str(c))
            append("digit.out")
            const_reg("digit.c", c)
            p.jump(loop)
        p.label(done)
        if tag == "add":
            p.load("digit.c")
            p.branch({1: tag + ".one"}, tag + ".return")
            p.label(tag + ".one")
            p.push(1)
            append("digit.out")
        p.label(tag + ".return")
        p.load("digit.out")
        p.call("trim")
        p.ret()

    p.label("umul")
    p.store("mul.b")
    p.store("mul.a")
    p.clear("mul.out")
    p.label("mul.loop")
    p.test("mul.b", "mul.digit", "mul.done")
    p.label("mul.digit")
    seq("mul.b")
    p.store("mul.count")
    p.label("mul.again")
    p.load("mul.count")
    p.emit(
        "MAP",
        dest="mul.repeat",
        cases={
            0: ("DROP", 0, "mul.shift"),
            **{n: ("MAP", n - 1, "mul.repeat") for n in range(1, 10)},
        },
    )
    p.label("mul.repeat")
    p.store("mul.count")
    p.load("mul.out")
    p.load("mul.a")
    p.call("uadd")
    p.store("mul.out")
    p.jump("mul.again")
    p.label("mul.shift")
    p.emit("EMPTY")
    p.push(0)
    p.emit("APPEND")
    p.load("mul.a")
    p.emit("CAT")
    p.store("mul.a")
    p.jump("mul.loop")
    p.label("mul.done")
    p.load("mul.out")
    p.ret()

    # Long division makes at most nine trial subtractions per quotient digit.
    p.label("udiv")
    p.store("div.b")
    p.emit("REVERSE")
    p.store("div.a")
    p.test("div.b", "div.start", "zero.division")
    p.label("div.start")
    p.clear("div.r")
    p.clear("div.q")
    p.label("div.loop")
    p.test("div.a", "div.digit", "div.done")
    p.label("div.digit")
    p.emit("EMPTY")
    seq("div.a")
    p.emit("APPEND")
    p.load("div.r")
    p.emit("CAT")
    p.call("trim")
    p.store("div.r")
    const_reg("div.count", 0)
    p.label("div.compare")
    p.load("div.r")
    p.load("div.b")
    p.call("cmp")
    p.branch({0: "div.accept"}, "div.subtract")
    p.label("div.subtract")
    p.load("div.r")
    p.load("div.b")
    p.call("usub")
    p.store("div.r")
    p.load("div.count")
    p.emit("MAP", cases={n: ("MAP", n + 1, None) for n in range(9)})
    p.store("div.count")
    p.jump("div.compare")
    p.label("div.accept")
    p.load("div.count")
    append("div.q")
    p.jump("div.loop")
    p.label("div.done")
    p.load("div.q")
    p.emit("REVERSE")
    p.call("trim")
    p.ret()

    # Signed numbers are (sign, magnitude). Keep zero positive.
    p.label("signed")
    p.emit("DUP")
    p.emit("TRUTH")
    p.branch({1: "signed.pair"}, "signed.zero")
    p.label("signed.zero")
    p.emit("SWAP")
    p.emit("DROP")
    p.push(0)
    p.emit("SWAP")
    p.label("signed.pair")
    p.emit("PAIR")
    p.ret()
    p.label("negate")
    p.emit("UNPAIR")
    p.emit("SWAP")
    p.emit("MAP", 0, cases={0: ("MAP", 1, None)})
    p.emit("SWAP")
    p.call("signed")
    p.ret()
    p.label("sminus")
    p.call("negate")
    p.jump("splus")
    for op in ("plus", "times", "divide", "mod"):
        p.label("s" + op)
        p.emit("UNPAIR")
        p.store("sg.b")
        p.store("sg.sb")
        p.emit("UNPAIR")
        p.store("sg.a")
        p.store("sg.sa")
        p.load("sg.sa")
        p.load("sg.sb")
        p.emit("EQ")
        if op == "plus":
            p.branch({1: "splus.sum"}, "splus.diff")
            p.label("splus.sum")
            p.load("sg.sa")
            p.load("sg.a")
            p.load("sg.b")
            p.call("uadd")
            p.call("signed")
            p.ret()
            p.label("splus.diff")
            p.load("sg.a")
            p.load("sg.b")
            p.call("cmp")
            p.branch({0: "splus.ba"}, "splus.ab")
            for suffix, x, y in (("ab", "a", "b"), ("ba", "b", "a")):
                p.label("splus." + suffix)
                p.load("sg.s" + x)
                p.load("sg." + x)
                p.load("sg." + y)
                p.call("usub")
                p.call("signed")
                p.ret()
        else:
            if op == "mod":
                p.emit("DROP")
                p.load("sg.sa")
            else:
                p.emit("MAP", 0, cases={0: ("MAP", 1, None)})
            p.load("sg.a")
            p.load("sg.b")
            p.call("umul" if op == "times" else "udiv")
            if op == "mod":
                p.emit("DROP")
                p.load("div.r")
            p.call("signed")
            p.ret()

    p.label("kind")
    p.call("peek")
    p.emit("DUP")
    p.emit("TRUTH")
    p.branch({1: "kind.token"}, "kind.end")
    p.label("kind.end")
    p.emit("DROP")
    p.push(0)
    p.ret()
    p.label("kind.token")
    p.emit("DUP")
    p.call("word.value")
    p.branch({255: "kind.operator"}, "kind.written")
    p.label("kind.written")
    p.emit("DROP")
    p.push(ord("w"))
    p.ret()
    p.label("kind.operator")
    ops = {
        "+": "+",
        "plus": "+",
        "-": "-",
        "minus": "-",
        "*": "*",
        "x": "*",
        "times": "*",
        "multiplied": "*",
        "divided": "/",
        "/": "/",
        "over": "/",
        "%": "%",
        "mod": "%",
        "modulo": "%",
        "(": "(",
        ")": ")",
        "?": "?",
        ".": ".",
        "=": "=",
    }
    for word, sym in ops.items():
        yes, no = uniq(), uniq()
        p.emit("DUP")
        p.literal(word)
        p.emit("EQ")
        p.branch({1: yes}, no)
        p.label(yes)
        p.emit("DROP")
        p.push(ord(sym))
        p.ret()
        p.label(no)
    p.emit("UNCONS")
    p.emit("SWAP")
    p.emit("DROP")
    p.emit("MAP", ord("!"), cases={n: ("MAP", ord("n"), None) for n in range(48, 58)})
    p.ret()

    p.label("calc")
    p.call("expr")
    p.label("calc.finish")
    p.call("kind")
    route_byte(
        {"?": "calc.punct", ".": "calc.punct", "=": "calc.punct"}, "calc.endcheck"
    )
    p.label("calc.punct")
    p.call("take")
    p.emit("DROP")
    p.label("calc.endcheck")
    p.test("q", "error", "calc.answer")
    p.label("calc.answer")
    p.emit("DUP")
    p.store("last.answer")
    p.jump("r.print")
    p.label("print.mag")
    p.emit("DUP")
    p.emit("TRUTH")
    p.branch({0: "calc.zero"}, "calc.digit")
    p.label("calc.zero")
    p.emit("EMIT", 48)
    p.emit("DROP")
    p.ret()
    p.label("calc.digit")
    p.emit("UNSNOC")
    p.emit("EMIT", cases={n: ("EMIT", 48 + n, None) for n in range(10)})
    p.emit("DROP")
    p.emit("DUP")
    p.emit("TRUTH")
    p.branch({1: "calc.digit"}, "calc.halt")
    p.label("calc.halt")
    p.emit("DROP")
    p.ret()

    for name, lower, ops in (
        ("expr", "term", {"+": "rplus", "-": "rminus"}),
        ("term", "atom", {"*": "rtimes", "/": "rdivide", "%": "rmod"}),
    ):
        p.label(name)
        p.call(lower)
        p.label(name + ".loop")
        p.call("kind")
        route_byte({k: name + v for k, v in ops.items()}, name + ".done")
        for target in ops.values():
            p.label(name + target)
            p.call("take")
            p.emit("DROP")
            if target in ("rtimes", "rdivide"):
                keep, skip = uniq(), uniq()
                p.call("peek")
                p.literal("by")
                p.emit("EQ")
                p.branch({1: skip}, keep)
                p.label(skip)
                p.call("take")
                p.emit("DROP")
                p.label(keep)
            p.call(lower)
            p.call(target)
            p.jump(name + ".loop")
        p.label(name + ".done")
        p.ret()

    p.label("atom")
    p.call("kind")
    route_byte(
        {
            "(": "atom.paren",
            "-": "atom.neg",
            "+": "atom.pos",
            "n": "atom.number",
            "w": "word.atom",
            ".": "atom.decimal",
        },
        "atom.word",
    )
    p.label("atom.word")
    p.call("take")
    p.literal("it")
    p.emit("EQ")
    p.branch({1: "atom.last"}, "error")
    p.label("atom.last")
    p.test("last.answer", "atom.recall", "error")
    p.label("atom.recall")
    p.load("last.answer")
    p.ret()
    for tag in ("neg", "pos", "paren"):
        p.label("atom." + tag)
        p.call("take")
        p.emit("DROP")
        if tag == "paren":
            p.call("expr")
            p.call("kind")
            route_byte({")": "atom.close"}, "error")
            p.label("atom.close")
            p.call("take")
            p.emit("DROP")
        else:
            p.call("atom")
            if tag == "neg":
                p.call("r.neg")
        p.ret()
    p.label("atom.decimal")
    p.load("q")
    p.emit("UNCONS")
    p.emit("DROP")
    p.emit("UNCONS")
    p.emit("SWAP")
    p.emit("DROP")
    p.emit("DUP")
    p.emit("TRUTH")
    p.branch({1: "atom.decimal.check"}, "error")
    p.label("atom.decimal.check")
    p.emit("UNCONS")
    p.emit("SWAP")
    p.emit("DROP")
    p.branch({v: "atom.decimal.zero" for v in range(48, 58)}, "error")
    p.label("atom.decimal.zero")
    p.push(0)
    p.emit("EMPTY")
    p.emit("PAIR")
    p.call("r.literal")
    p.ret()
    p.label("atom.number")
    p.call("take")
    p.emit("OPEN")
    p.emit("EMPTY")
    p.label("atom.read")
    p.emit("READ")
    p.emit(
        "DROP",
        dest="error",
        cases={
            0: ("DROP", 0, "atom.done"),
            **{n: ("MAP", n - 48, "atom.append") for n in range(48, 58)},
        },
    )
    p.label("atom.append")
    p.emit("APPEND")
    p.jump("atom.read")
    p.label("atom.done")
    p.emit("REVERSE")
    p.call("trim")
    p.push(0)
    p.emit("SWAP")
    p.emit("PAIR")
    p.call("r.literal")
    p.ret()
