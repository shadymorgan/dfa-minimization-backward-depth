"""main.py - command line demo.

Examples:
  python main.py examples/abb_dfa.json
  python main.py examples/paper_example.json --mode paper
  python main.py examples/mod3_redundant.json --mode classic --words aaa aa aaaaaa
  python main.py examples/abb_dfa.json --output minimal.json
"""
import argparse
import random

from backward_depth_min import minimize
from dfa import DFA, equivalent


def show(dfa, mode, words, output):
    result = minimize(dfa, mode)
    s = result.stats
    print(f"=== mode: {mode} ===")
    print(f"states: {s['original_states']} -> {s['final_states']}   "
          f"(reachable: {s['reachable_states']}, blocks after phase A: {s['coarse_blocks']}, "
          f"refinement rounds: {s['refine_rounds']}, hash-bucket collisions: {s['collisions']})")
    print("merged groups:", result.groups if result.groups else "none")
    print("minimal DFA:")
    print(result.dfa.format_table())
    if mode == "classic":
        print("same language as the input DFA:", equivalent(dfa, result.dfa))
    for w in words:
        a, b = dfa.accepts(w), result.dfa.accepts(w)
        print(f"word {w!r:<12} original={'ACCEPT' if a else 'reject':<7}"
              f" minimal={'ACCEPT' if b else 'reject':<7} {'ok' if a == b else 'DIFFERENT'}")
    if output:
        result.dfa.save(output)
        print("saved to", output)
    print()


def main():
    ap = argparse.ArgumentParser(description="DFA minimization with backward depth information")
    ap.add_argument("input", help="DFA in JSON format (see examples/)")
    ap.add_argument("--mode", choices=["paper", "classic", "both"], default="both")
    ap.add_argument("--words", nargs="*", help="test words (one character = one symbol)")
    ap.add_argument("--output", help="save the minimal DFA to this JSON file")
    args = ap.parse_args()

    dfa = DFA.load(args.input)
    words = args.words
    if words is None:                          # a few reproducible random words
        rng = random.Random(1)
        words = ["".join(rng.choice(dfa.alphabet) for _ in range(rng.randint(0, 8)))
                 for _ in range(5)]
    modes = ["paper", "classic"] if args.mode == "both" else [args.mode]
    print(f"input: {args.input}  ({len(dfa.states)} states, alphabet {''.join(dfa.alphabet)})\n")
    for m in modes:
        show(dfa, m, words, args.output if len(modes) == 1 else None)


if __name__ == "__main__":
    main()
