"""Generate from a compiled model. Pass a prompt, or use interactive dialogue."""

import argparse

from model import DEFAULT_WEIGHTS, Model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", nargs="?")
    parser.add_argument("--weights", default=DEFAULT_WEIGHTS)
    args = parser.parse_args()
    session = Model(args.weights).session()
    if args.prompt is not None:
        print(session.reply(args.prompt))
        return
    while True:
        try:
            prompt = input("You> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        try:
            print("Model>", session.reply(prompt))
        except (ValueError, RuntimeError) as exc:
            print("Model error:", exc)


if __name__ == "__main__":
    main()
