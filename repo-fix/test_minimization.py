"""Test cases for the backward-depth DFA minimization.

Run from the project folder:   python -m unittest discover -s tests -t . -v
"""
import os
import random
import unittest

from backward_depth_min import backward_depths, minimize, xor_hash
from dfa import DFA, equivalent
from reference import hopcroft_blocks

EX = os.path.join(os.path.dirname(__file__), "..", "examples")


def load(name):
    return DFA.load(os.path.join(EX, name))


def as_partition(blocks):
    """Make a partition comparable: set of frozensets."""
    return {frozenset(b) for b in blocks}


class TestPaperExample(unittest.TestCase):
    """The 20-state DFA of Table 1 in the paper (ab.*cd, ef.*gh)."""

    def setUp(self):
        self.dfa = load("paper_example.json")

    def test_paper_mode_reproduces_paper_result(self):
        res = minimize(self.dfa, "paper")
        self.assertEqual(len(res.dfa.states), 16)        # 20 -> 16
        self.assertEqual(as_partition(res.groups),
                         {frozenset({3, 5}), frozenset({4, 9}), frozenset({12, 14, 16})})

    def test_classic_mode_merges_two_more_states(self):
        res = minimize(self.dfa, "classic")
        self.assertEqual(len(res.dfa.states), 15)        # 18 and 19 are also merged
        self.assertIn(frozenset({18, 19}), as_partition(res.groups))

    def test_backward_depth_values(self):
        # hand-checked against Table 2 of the paper (column of final state 19)
        bd = backward_depths(self.dfa, [19])
        self.assertEqual([bd[0], bd[3], bd[12], bd[13], bd[17], bd[19]],
                         [6, 4, 2, 4, 1, 0])

    def test_classic_result_has_same_language(self):
        self.assertTrue(equivalent(self.dfa, minimize(self.dfa, "classic").dfa))

    def test_words(self):
        res = minimize(self.dfa, "classic").dfa
        for w in ["abcd", "efgh", "abefghcd", "ab", "abxcd"[:4], "", "cd", "efab"]:
            self.assertEqual(self.dfa.accepts(w), res.accepts(w), w)


class TestSmallCases(unittest.TestCase):
    def test_abb_dfa_5_to_4(self):
        dfa = load("abb_dfa.json")
        for mode in ("paper", "classic"):
            res = minimize(dfa, mode)
            self.assertEqual(len(res.dfa.states), 4)
            self.assertEqual(as_partition(res.groups), {frozenset({"A", "C"})})
            for w in ["abb", "aabb", "babb", "ab", "abba", "", "bbabb"]:
                self.assertEqual(dfa.accepts(w), res.dfa.accepts(w), w)

    def test_backward_depth_abb(self):
        bd = backward_depths(load("abb_dfa.json"), ["E"])
        self.assertEqual(bd, {"A": 3, "B": 2, "C": 3, "D": 1, "E": 0})

    def test_cyclic_dfa_modes_differ(self):
        # states 0 and 3 are both final.  Classic: i and i+3 are equivalent.
        # Paper mode keeps final states apart, so nothing can be merged.
        dfa = load("mod3_redundant.json")
        self.assertEqual(len(minimize(dfa, "classic").dfa.states), 3)
        self.assertEqual(len(minimize(dfa, "paper").dfa.states), 6)
        self.assertTrue(equivalent(dfa, minimize(dfa, "classic").dfa))
        self.assertTrue(equivalent(dfa, minimize(dfa, "paper").dfa))

    def test_partial_dfa(self):
        dfa = load("partial_dfa.json")
        for mode in ("paper", "classic"):
            res = minimize(dfa, mode)
            self.assertEqual(len(res.dfa.states), 3)
            self.assertEqual(as_partition(res.groups), {frozenset({"s1", "s2"})})
            self.assertTrue(equivalent(dfa, res.dfa))

    def test_already_minimal_dfa_is_unchanged(self):
        # even/odd number of a's
        dfa = DFA(["e", "o"], ["a"], {"e": {"a": "o"}, "o": {"a": "e"}}, "e", ["e"])
        for mode in ("paper", "classic"):
            res = minimize(dfa, mode)
            self.assertEqual(len(res.dfa.states), 2)
            self.assertEqual(res.groups, [])

    def test_unreachable_states_are_removed(self):
        dfa = DFA(["p", "q", "x"], ["a"], {"p": {"a": "q"}, "q": {"a": "q"}, "x": {"a": "p"}},
                  "p", ["q"])
        res = minimize(dfa, "classic")
        self.assertEqual(res.stats["reachable_states"], 2)
        self.assertEqual(len(res.dfa.states), 2)

    def test_no_final_state(self):
        dfa = DFA([0, 1, 2], ["a", "b"],
                  {0: {"a": 1, "b": 2}, 1: {"a": 1, "b": 1}, 2: {"a": 0, "b": 2}}, 0, [])
        for mode in ("paper", "classic"):
            res = minimize(dfa, mode)
            self.assertEqual(len(res.dfa.states), 1)
            self.assertFalse(res.dfa.accepts("abab"))

    def test_all_states_final(self):
        dfa = DFA([0, 1, 2], ["a"], {0: {"a": 1}, 1: {"a": 2}, 2: {"a": 0}}, 0, [0, 1, 2])
        self.assertEqual(len(minimize(dfa, "classic").dfa.states), 1)

    def test_single_state(self):
        dfa = DFA(["s"], ["a"], {"s": {"a": "s"}}, "s", ["s"])
        self.assertEqual(len(minimize(dfa, "paper").dfa.states), 1)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            DFA(["a"], ["x"], {"a": {"x": "zzz"}}, "a", [])      # unknown target
        with self.assertRaises(ValueError):
            DFA(["a"], ["x"], {}, "b", [])                       # unknown start
        with self.assertRaises(ValueError):
            minimize(load("abb_dfa.json"), "wrong-mode")

    def test_xor_hash_is_deterministic(self):
        self.assertEqual(xor_hash((1, 2, 3)), xor_hash((1, 2, 3)))
        self.assertNotEqual(xor_hash((1, 2, 3)), xor_hash((3, 2, 1)))


def random_redundant_dfa(rng):
    """Random complete DFA built with redundancy: every base state is copied
    several times, so many equivalent states exist."""
    m, copies, k = rng.randint(2, 8), rng.randint(1, 5), rng.randint(1, 4)
    alphabet = "abcd"[:k]
    base = [[rng.randrange(m) for _ in range(k)] for _ in range(m)]
    base_final = [rng.random() < 0.4 for _ in range(m)]
    states = list(range(m * copies))
    delta, finals = {}, []
    for i in range(m):
        for c in range(copies):
            s = i * copies + c
            delta[s] = {a: base[i][j] * copies + rng.randrange(copies)
                        for j, a in enumerate(alphabet)}
            if base_final[i]:
                finals.append(s)
    return DFA(states, alphabet, delta, 0, finals)


class TestRandomAgainstReference(unittest.TestCase):
    """Compare with a Hopcroft-style reference on 300 random DFAs."""

    def test_random_dfas(self):
        rng = random.Random(2026)
        for _ in range(300):
            dfa = random_redundant_dfa(rng)
            words = ["".join(rng.choice(dfa.alphabet) for _ in range(rng.randint(0, 10)))
                     for _ in range(25)]

            classic = minimize(dfa, "classic")
            self.assertEqual(as_partition(classic.blocks),
                             as_partition(hopcroft_blocks(dfa, False)))
            self.assertTrue(equivalent(dfa, classic.dfa))

            paper = minimize(dfa, "paper")
            self.assertEqual(as_partition(paper.blocks),
                             as_partition(hopcroft_blocks(dfa, True)))
            self.assertTrue(equivalent(dfa, paper.dfa))
            self.assertGreaterEqual(len(paper.dfa.states), len(classic.dfa.states))

            reach = dfa.remove_unreachable()
            for w in words:
                self.assertEqual(dfa.accepts(w), classic.dfa.accepts(w))
                # paper mode keeps the identity of the final state that is reached
                s = reach.run(w)
                self.assertEqual(paper.dfa.run(w), paper.block_of[s])


if __name__ == "__main__":
    unittest.main()
