"""Build the complete one-billion-weight checkpoint offline."""

import argparse
import re

from arithmetic import arithmetic
from assembler import Program
from dialogue import entries
from language import TENS, emit_commands, emit_facts, emit_number_words
from model import DEFAULT_WEIGHTS, SHAPE
from rational import rationals
from reasoning import reasoning


def compile_program():
    p = Program()

    def append(name):
        p.load(name)
        p.emit("SWAP")
        p.emit("APPEND")
        p.store(name)

    def dispatch(register, choices, fallback, prefix):
        for idx, (word, target) in enumerate(choices.items()):
            nxt = f"{prefix}.next{idx}"
            p.load(register)
            p.literal(word)
            p.emit("EQ")
            p.branch({1: target}, nxt)
            p.label(nxt)
        p.jump(fallback)

    # Byte tokenizer. A token is a maximal run of letters/digits/apostrophes,
    # including UTF-8 bytes, or one punctuation byte.
    p.clear("tokens")
    p.clear("lexeme")
    p.clear("canonical")
    p.emit("INPUT")
    p.emit("OPEN")
    p.label("lex.loop")
    p.emit("READ")
    p.label("lex.classify")
    cases = {}
    for b in range(256):
        if b == 0:
            action = ("DROP", 0, "lex.end")
        elif b in b" \t\n\r\v\f":
            action = ("DROP", 0, "lex.space")
        elif b >= 128 or chr(b).isalnum() or b == 39:
            action = ("MAP", b + 32 if 65 <= b <= 90 else b, "lex.word")
        else:
            action = ("NOP", 0, "lex.punct")
        cases[b] = action
    cases[45] = ("DROP", 0, "lex.hyphen")
    p.emit(cases=cases)
    p.label("lex.hyphen")
    for i, word in enumerate(TENS):
        nxt = f"lex.hyph.{i}"
        p.load("lexeme")
        p.literal(word)
        p.emit("EQ")
        p.branch({1: "lex.hyphen.peek"}, nxt)
        p.label(nxt)
    p.push(45)
    p.jump("lex.punct")
    p.label("lex.hyphen.peek")
    p.emit("READ")
    letters = list(range(65, 91)) + list(range(97, 123))
    p.emit(
        "NOP",
        dest="lex.hyphen.minus",
        cases={b: ("NOP", 0, "lex.hyphen.join") for b in letters},
    )
    p.label("lex.hyphen.minus")
    p.call("lex.flush")
    p.emit("EMPTY")
    p.emit("APPENDI", 45)
    append("tokens")
    p.jump("lex.classify")
    p.label("lex.hyphen.join")
    p.call("lex.flush")
    p.jump("lex.classify")
    p.label("lex.word")
    append("lexeme")
    p.jump("lex.loop")
    p.label("lex.space")
    p.call("lex.flush")
    p.jump("lex.loop")
    p.label("lex.punct")
    p.call("lex.flush")
    p.emit("EMPTY")
    p.emit("SWAP")
    p.emit("APPEND")
    append("tokens")
    p.jump("lex.loop")
    p.label("lex.flush")
    p.test("lexeme", "lex.save", "lex.return")
    p.label("lex.save")
    p.load("lexeme")
    append("tokens")
    p.test("canonical", "lex.join", "lex.concat")
    p.label("lex.join")
    p.load("canonical")
    p.emit("APPENDI", 32)
    p.store("canonical")
    p.label("lex.concat")
    p.load("canonical")
    p.load("lexeme")
    p.emit("CAT")
    p.store("canonical")
    p.clear("lexeme")
    p.label("lex.return")
    p.ret()
    p.label("lex.end")
    p.call("lex.flush")
    p.load("tokens")
    p.store("q")
    p.test("q", "lex.trie", "fallback")
    p.label("lex.trie")
    p.load("canonical")
    p.emit("OPEN")
    p.emit("READ")
    p.jump("trie")

    for name in ("take", "peek"):
        p.label(name)
        p.load("q")
        p.emit("UNCONS")
        p.emit("SWAP")
        if name == "take":
            p.store("q")
        else:
            p.emit("DROP")
        p.ret()
    p.label("say")
    p.emit("OPEN")
    p.label("say.read")
    p.emit("READ")
    p.emit("EMIT", "byte", dest="say.next", cases={0: ("DROP", 0, "say.done")})
    p.label("say.next")
    p.emit("DROP")
    p.jump("say.read")
    p.label("say.done")
    p.ret()

    p.label("dispatch")
    p.call("peek")
    p.store("first")
    dispatch(
        "first",
        {
            "add": "command.add",
            "subtract": "command.subtract",
            "multiply": "command.multiply",
            "divide": "command.divide",
            "remember": "fact.learn",
            "how": "prefix.how",
            "all": "reason",
            "if": "reason",
            "given": "reason",
            "my": "chat.my",
            "call": "chat.call",
            "what": "prefix.what",
            "what's": "prefix.drop",
            "calculate": "prefix.drop",
            "compute": "prefix.drop",
            "evaluate": "prefix.drop",
            "please": "prefix.polite",
            "it": "calc",
        },
        "bare",
        "entry",
    )
    p.label("prefix.how")
    p.call("take")
    p.emit("DROP")
    p.call("take")
    p.literal("much")
    p.emit("EQ")
    p.branch({1: "prefix.howis"}, "fallback")
    p.label("prefix.howis")
    p.call("take")
    p.literal("is")
    p.emit("EQ")
    p.branch({1: "prefix.check"}, "fallback")
    p.label("prefix.polite")
    p.call("take")
    p.emit("DROP")
    p.jump("dispatch")
    p.label("prefix.what")
    p.call("take")
    p.emit("DROP")
    p.call("take")
    p.literal("is")
    p.emit("EQ")
    p.branch({1: "prefix.check"}, "fallback")
    p.label("prefix.drop")
    p.call("take")
    p.emit("DROP")
    p.label("prefix.check")
    p.call("peek")
    p.store("first")
    p.load("first")
    p.literal("it")
    p.emit("EQ")
    p.branch({1: "calc"}, "bare")
    p.label("bare")
    p.test("first", "bare.test", "fallback")
    p.label("bare.test")
    p.load("first")
    p.emit("UNCONS")
    p.emit("SWAP")
    p.emit("DROP")
    p.branch({k: "calc" for k in b"0123456789(+.-"}, "bare.word")
    p.label("bare.word")
    p.load("first")
    p.call("word.value")
    p.branch({255: "fact.recall"}, "calc")

    p.label("chat.my")
    p.call("take")
    p.emit("DROP")
    p.call("take")
    p.store("field")
    dispatch(
        "field",
        {"name": "chat.expectis", "favorite": "chat.fav", "favourite": "chat.fav"},
        "fallback",
        "memory.field",
    )
    p.label("chat.expectis")
    p.call("take")
    p.literal("is")
    p.emit("EQ")
    p.branch({1: "chat.name"}, "fallback")
    p.label("chat.call")
    p.call("take")
    p.emit("DROP")
    p.call("take")
    p.literal("me")
    p.emit("EQ")
    p.branch({1: "chat.name"}, "fallback")
    p.label("chat.name")
    p.test("q", "chat.name.read", "fallback")
    p.label("chat.name.read")
    p.call("take")
    p.emit("UNCONS")
    p.emit("MAP", "byte", cases={b: ("MAP", b - 32, None) for b in range(97, 123)})
    p.emit("EMPTY")
    p.emit("SWAP")
    p.emit("APPEND")
    p.emit("SWAP")
    p.emit("CAT")
    p.store("user.name")
    p.literal("Nice to meet you, ")
    p.call("say")
    p.load("user.name")
    p.call("say")
    p.emit("EMIT", 46)
    p.emit("HALT")
    p.label("chat.fav")
    p.call("take")
    p.store("field")
    dispatch(
        "field",
        {"color": "chat.color.is", "colour": "chat.color.is"},
        "fallback",
        "color.field",
    )
    p.label("chat.color.is")
    p.call("take")
    p.literal("is")
    p.emit("EQ")
    p.branch({1: "chat.color.check"}, "fallback")
    p.label("chat.color.check")
    p.test("q", "chat.color.read", "fallback")
    p.label("chat.color.read")
    p.call("take")
    p.store("user.color")
    p.literal("I'll remember that your favorite color is ")
    p.call("say")
    p.load("user.color")
    p.call("say")
    p.emit("EMIT", 46)
    p.emit("HALT")
    for tag, reg, intro, empty in (
        ("name", "user.name", "Your name is ", "What should I call you?"),
        (
            "color",
            "user.color",
            "Your favorite color is ",
            "What is your favorite color?",
        ),
    ):
        p.label("recall." + tag)
        p.test(reg, "recall." + tag + ".yes", "recall." + tag + ".no")
        p.label("recall." + tag + ".yes")
        p.literal(intro)
        p.call("say")
        p.load(reg)
        p.call("say")
        p.emit("EMIT", 46)
        p.emit("HALT")
        p.label("recall." + tag + ".no")
        p.literal(empty)
        p.call("say")
        p.emit("HALT")
    p.label("followup")
    p.test("more", "followup.say", "fallback")
    p.label("followup.say")
    p.load("more")
    p.call("say")
    p.emit("HALT")
    for tag, msg in (
        ("mod.integer", "Remainder requires integer operands."),
        ("error", "I couldn't parse that expression. Try (12 + 3) * 4."),
        ("zero.division", "Division by zero is undefined."),
        (
            "logic.error",
            "Try rules like 'If A then B. Given A. Is B true?' or 'All owls are birds. Are owls birds?'",
        ),
        ("logic.unknown", "That does not follow from the stated rules."),
        (
            "fallback",
            "I don't know how to answer that. I can work through arithmetic expressions, explicit rules, and a small set of conversation topics.",
        ),
    ):
        p.label(tag)
        p.literal(msg)
        p.call("say")
        p.emit("HALT")

    arithmetic(p)
    rationals(p)
    reasoning(p)
    emit_commands(p)
    emit_number_words(p)
    emit_facts(p)
    phrases = []
    for i, (forms, answer, more) in enumerate(entries()):
        target = f"reply.{i}"
        p.label(target)
        p.literal(more)
        p.store("more")
        p.literal(answer)
        p.call("say")
        p.emit("HALT")
        phrases.append((forms, target))
    for forms, target in [
        (
            (
                "what is my name",
                "what's my name",
                "do you remember my name",
                "who am i",
            ),
            "recall.name",
        ),
        (
            (
                "what is my favorite color",
                "what's my favorite color",
                "what is my favourite colour",
                "what is my favorite colour",
                "do you remember my favorite color",
            ),
            "recall.color",
        ),
        (
            (
                "tell me more",
                "why",
                "go on",
                "say more",
                "continue",
                "what else",
                "can you elaborate",
            ),
            "followup",
        ),
    ]:
        phrases.insert(0, (forms, target))
    p.emit_strings()

    # Fill the remaining finite-control budget with complete, reachable dialogue
    # paths. Never truncate a phrase. Begin with every topic's primary wording.
    budget = SHAPE[0] - len(p.code)
    children, answers = [{}], [None]
    registered = 0

    def add(phrase, target):
        nonlocal registered
        if len(children) >= budget:
            return
        phrase = " ".join(re.findall(r"[a-z0-9']+", phrase.lower())).encode()
        node = 0
        for b in phrase:
            if b not in children[node]:
                children[node][b] = len(children)
                children.append({})
                answers.append(None)
            node = children[node][b]
        if answers[node] is None:
            answers[node] = target
            registered += 1

    qualifiers = [
        ("", ""),
        ("please ", ""),
        ("", " please"),
        ("", " in simple terms"),
        ("", " for me"),
        ("could you ", ""),
        ("", " briefly"),
        ("hey ", ""),
        ("", " today"),
        ("", " in plain english"),
        ("", " again"),
        ("", " for a beginner"),
    ]
    for lead, tail in qualifiers:
        for n in range(max(len(forms) for forms, _ in phrases)):
            for forms, target in phrases:
                if n < len(forms):
                    add(lead + forms[n] + tail, target)
    # Share equivalent accepting leaves to hit the exact budget without
    # allocating inert states or cutting off the final accepted phrase.
    excess = len(children) - budget
    aliases = {}
    representatives = {}
    for i, (edges, answer) in enumerate(zip(children, answers)):
        if len(aliases) >= excess:
            break
        if edges or answer is None:
            continue
        if answer in representatives:
            aliases[i] = representatives[answer]
        else:
            representatives[answer] = i
    keep = [i for i in range(len(children)) if i not in aliases]
    index = {old: new for new, old in enumerate(keep)}
    children = [
        {b: index[aliases.get(dst, dst)] for b, dst in children[i].items()}
        for i in keep
    ]
    answers = [answers[i] for i in keep]
    if len(children) != budget:
        raise ValueError(f"Dialogue uses {len(children)} of {budget} control states")
    p.label("trie")
    base = len(p.code)
    for transitions, answer in zip(children, answers):
        choices = {b: ("NEXT", 0, base + dest) for b, dest in transitions.items()}
        if answer:
            choices[0] = ("DROP", 0, answer)
        p.emit("DROP", dest="dispatch", cases=choices)
    return p, registered, budget


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=DEFAULT_WEIGHTS)
    args = parser.parse_args()
    program, forms, trie_states = compile_program()
    program.encode(args.output)
    print(
        f"{args.output}: {SHAPE}, 1,000,000,000 int8 parameters; {forms} dialogue forms, {trie_states} trie states, {len(program.regs)} activation registers"
    )
