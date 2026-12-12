# DFA Minimization Based on Backward Depth Information

**CS311: Introduction to Theoretical Computer Science: Individual Final Project (Phase 2)**
Student: Shady Keroles, ID 24030138
Course: CS311, Phase 2: Python implementation and GitHub submission.


A Python implementation of the DFA minimization algorithm from the paper below.

## Paper reference

> D. Liu, Z. Huang, Y. Zhang, X. Guo, S. Su,
> **"Efficient Deterministic Finite Automata Minimization Based on Backward Depth Information"**,
> *PLOS ONE* 11(11): e0165864, 2016.
> DOI: <https://doi.org/10.1371/journal.pone.0165864>

## What the project does

A DFA can contain *equivalent* states (states that no input word can tell apart). Minimization merges them and gives a smaller DFA that accepts the same language.

The paper's idea has two phases:

1. **Phase A, coarse partition.** Reverse all transitions. Run a breadth-first search from the final state(s). The *backward depth* of a state is the length of the shortest word that leads from it to a final state. States with different backward depth cannot be equivalent, so states are grouped by their backward depth information (stored in a hash table).
2. **Phase B, refinement.** In each block, look at the blocks reached by every input symbol (the state's *signature*). Hash the signatures with an XOR hash. States with different signatures are split into different blocks. Repeat until no new block appears. Hash collisions are inspected by comparing the exact signatures.

Each final block becomes one state of the minimal DFA.

## Files

| File | Purpose |
|---|---|
| `dfa.py` | `DFA` class (JSON load/save, `run`, `accepts`, `remove_unreachable`) and `equivalent()` (language equality check) |
| `backward_depth_min.py` | **The paper's algorithm**: `coarse_partition()` (phase A), `refine()` (phase B), `minimize()` |
| `reference.py` | A simple Hopcroft-style minimizer, used only by the tests as a reference |
| `main.py` | Command line demo |
| `examples/` | Sample input DFAs in JSON format |
| `tests/test_minimization.py` | 17 test cases (`unittest`) |
| `sample_outputs/` | Saved outputs of the demo and of the tests |

## How to run

Requires Python 3.8+. No external libraries (see `requirements.txt`).
If `python` is not found on Windows, use `py` instead of `python`.


```bash
# run the demo on an example (both modes)
python main.py examples/abb_dfa.json
python main.py examples/paper_example.json --mode paper
python main.py examples/mod3_redundant.json --mode classic --words aaa aa aaaaaa

# save the minimal DFA to a JSON file
python main.py examples/abb_dfa.json --mode classic --output minimal.json

# run all the tests
python -m unittest discover -s tests -t . -v
```

### Input format (JSON)

```json
{
  "alphabet": ["a", "b"],
  "states": ["A", "B", "C"],
  "start": "A",
  "finals": ["C"],
  "transitions": { "A": {"a": "B", "b": "A"}, "B": {"a": "C"}, "C": {} }
}
```

A missing transition means "no move" (partial DFAs are supported). Words given with `--words` are read one character per symbol.

### Use as a library

```python
from dfa import DFA
from backward_depth_min import minimize

dfa = DFA.load("examples/abb_dfa.json")
result = minimize(dfa, mode="classic")      # or mode="paper"
print(result.groups)                        # [['A', 'C']]
print(result.dfa.format_table())
print(result.dfa.accepts("abb"))            # True
```

## Two modes

| Mode | Final states | When to use |
|---|---|---|
| `paper` | every final state is treated as **different** (one BFS per final state). This is what the paper does; it targets DFAs where each final state means a different match, e.g. network pattern matching | reproduces the paper's results |
| `classic` | all final states are **alike** (one BFS from the set of all final states). This is the textbook definition of DFA minimization | normal DFAs |

## Sample input and output

`examples/abb_dfa.json` is a DFA for words over {a, b} that end with `abb` (5 states; `A` and `C` behave the same):

```
=== mode: classic ===
states: 5 -> 4   (blocks after phase A: 4, refinement rounds: 0)
merged groups: [['A', 'C']]
        a    b
-> 0    1    0
   1    1    2
   2    1    3
  *3    1    0
```

`examples/paper_example.json` is the 20-state DFA from the paper (regular expressions `ab.*cd` and `ef.*gh`):

```
mode paper   : 20 -> 16 states, merged groups [[3, 5], [4, 9], [12, 14, 16]]   (same as the paper)
mode classic : 20 -> 15 states, merged groups [[3, 5], [4, 9], [12, 14, 16], [18, 19]]
```

More outputs are in `sample_outputs/`.

## Test cases

`python -m unittest discover -s tests -t . -v` runs 17 tests:

* **The paper's example:** result is 16 states with exactly the groups reported in the paper; backward depth values are checked against Table 2 of the paper.
* **Small cases:** `(…)abb` DFA (5 to 4 states); a cyclic DFA; a partial DFA; an already minimal DFA (unchanged); unreachable states; no final state; all states final; a single state; invalid input (errors).
* **300 random DFAs** (built with many equivalent states). For each one the result is compared with the Hopcroft-style reference in `reference.py`: the **partition into blocks is identical**, the minimal DFA accepts the same language (`equivalent()`), and 25 random words give the same answer.

All tests pass (see `sample_outputs/test_results.txt`).
Expected result: `Ran 17 tests ... OK`.

## Simplifications and differences from the paper

1. **Language and tools.** The paper used C++; this is Python. I did **not** repeat the paper's speed experiments (running times in Python are not comparable with the C++ ones). Correctness is checked with tests instead.
2. **Unreachable states** are removed first (the paper does not discuss them).
3. **Symbol of the shortest path.** The paper stores "the last symbol on the shortest path" as part of the backward depth information. I use the lexicographically smallest symbol that leads one step closer to the final state, so the value does not depend on the search order.
4. **Hash table.** Phase A uses a Python `dict` as the hash table. Phase B uses an explicit XOR hash with a bucket array of size *n* and an explicit collision inspection, as described in the paper. The paper's pseudocode figures were not available as text, so the code follows the written description.
5. **Final states.** Implementing the paper showed that its backward depth is measured to *each* final state separately, so two equivalent final states (such as states 18 and 19 of the paper's example) are never merged. That is why the paper's example gives 16 states while the textbook minimal DFA has 15. I kept this behaviour as `paper` mode and added `classic` mode (one BFS from all final states) for ordinary DFAs. In `classic` mode the result always equals the textbook minimal DFA (verified by the random tests).
6. **Missing transitions** are treated as a special "no transition" target. An explicit dead state is therefore *not* merged with a missing transition.
7. The paper states a time complexity of O(n). This was **not proved or measured here**. One BFS per final state and repeated refinement rounds can cost more in the worst case.

## Acknowledgements

* The algorithm is from the paper cited above. Definitions follow the CS311 course material and standard textbooks (Hopcroft, Motwani, Ullman).
* `reference.py` follows Hopcroft's partition-refinement idea (J. Hopcroft, "An n log n algorithm for minimizing states in a finite automaton", 1971), used only for testing.
* An AI assistant (Claude) was used to help write and document the code. The author reviewed the code and can explain it.
