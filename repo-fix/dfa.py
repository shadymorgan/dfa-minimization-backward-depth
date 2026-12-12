"""dfa.py - a small DFA class and helper functions used by the project.

A DFA is stored as (states, alphabet, delta, start, finals).
The transition function may be PARTIAL: a missing transition means
"no move" (the word is rejected).  This is how the paper's method also
works on incomplete DFAs.
"""
import json
from collections import deque


class DFA:
    def __init__(self, states, alphabet, delta, start, finals):
        self.states = list(states)
        self.alphabet = sorted(alphabet)
        # delta[state][symbol] -> state   (missing key = no transition)
        self.delta = {s: dict(delta.get(s, {})) for s in self.states}
        self.start = start
        self.finals = set(finals)
        self._validate()

    # ------------------------------------------------------------------ checks
    def _validate(self):
        """Raise ValueError if the five-tuple is not a legal DFA."""
        state_set = set(self.states)
        if len(state_set) != len(self.states):
            raise ValueError("duplicate states")
        if self.start not in state_set:
            raise ValueError("start state is not in the state set")
        if not self.finals <= state_set:
            raise ValueError("some final states are not in the state set")
        for s, row in self.delta.items():
            for a, t in row.items():
                if a not in self.alphabet:
                    raise ValueError(f"symbol {a!r} (state {s!r}) is not in the alphabet")
                if t not in state_set:
                    raise ValueError(f"transition {s!r} --{a}--> {t!r} goes to an unknown state")

    # --------------------------------------------------------------- behaviour
    def run(self, word):
        """Return the state reached after reading `word`, or None if stuck."""
        s = self.start
        for a in word:
            s = self.delta[s].get(a)
            if s is None:
                return None
        return s

    def accepts(self, word):
        """True if the DFA accepts `word`."""
        s = self.run(word)
        return s is not None and s in self.finals

    def remove_unreachable(self):
        """Return a new DFA that keeps only states reachable from the start."""
        seen = {self.start}
        queue = deque([self.start])
        while queue:
            s = queue.popleft()
            for t in self.delta[s].values():
                if t not in seen:
                    seen.add(t)
                    queue.append(t)
        keep = [s for s in self.states if s in seen]
        return DFA(keep, self.alphabet, {s: self.delta[s] for s in keep},
                   self.start, self.finals & seen)

    # ---------------------------------------------------------------- file I/O
    @classmethod
    def from_dict(cls, data):
        """Build a DFA from a JSON-style dict (see README for the format)."""
        states = data["states"]
        trans = data.get("transitions", {})
        delta = {s: trans.get(str(s), {}) for s in states}
        return cls(states, data["alphabet"], delta, data["start"], data["finals"])

    def to_dict(self):
        return {
            "alphabet": self.alphabet,
            "states": self.states,
            "start": self.start,
            "finals": sorted(self.finals, key=str),
            "transitions": {str(s): self.delta[s] for s in self.states},
        }

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    # ---------------------------------------------------------------- printing
    def format_table(self):
        """Return the transition table as text ('->' start, '*' final)."""
        width = max(len(str(s)) for s in self.states) + 3
        head = " " * (width + 1) + " ".join(f"{a:>{width}}" for a in self.alphabet)
        lines = [head]
        for s in self.states:
            mark = ("->" if s == self.start else "  ") + ("*" if s in self.finals else " ")
            name = f"{mark}{s}"
            row = " ".join(f"{str(self.delta[s].get(a, '-')):>{width}}" for a in self.alphabet)
            lines.append(f"{name:<{width + 1}}{row}")
        return "\n".join(lines)


def equivalent(d1, d2):
    """True if two DFAs accept exactly the same language.

    Breadth-first search over pairs of states (product automaton).
    None plays the role of the implicit dead state of a partial DFA.
    """
    alphabet = sorted(set(d1.alphabet) | set(d2.alphabet))
    start = (d1.start, d2.start)
    seen = {start}
    queue = deque([start])
    while queue:
        p, r = queue.popleft()
        p_acc = p is not None and p in d1.finals
        r_acc = r is not None and r in d2.finals
        if p_acc != r_acc:
            return False
        for a in alphabet:
            np_ = None if p is None else d1.delta[p].get(a)
            nr = None if r is None else d2.delta[r].get(a)
            if (np_, nr) not in seen:
                seen.add((np_, nr))
                queue.append((np_, nr))
    return True
