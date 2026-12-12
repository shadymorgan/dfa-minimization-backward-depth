"""backward_depth_min.py - DFA minimization using backward depth information.

Implementation of the method in:
  Liu D., Huang Z., Zhang Y., Guo X., Su S. (2016).
  "Efficient Deterministic Finite Automata Minimization Based on Backward
  Depth Information". PLOS ONE 11(11): e0165864.
  https://doi.org/10.1371/journal.pone.0165864

Two phases:
  Phase A (coarse partition): build the reversed DFA, run a breadth-first
          search from the final state(s) to get the backward depth of every
          state, and group states that have the same backward depth info.
  Phase B (refinement): inside each block, hash the blocks reached by each
          input symbol, split the block when the hashes differ, repeat until
          no new block appears, and inspect hash collisions.

Two modes:
  "paper"   - as in the paper: every final state is treated as DIFFERENT
              (e.g. each final state is a different matched pattern), so a
              separate BFS is run from each final state.
  "classic" - textbook DFA minimization: all final states are alike, so ONE
              BFS is run from the set of all final states.
"""
from collections import defaultdict, deque

from dfa import DFA


# ----------------------------------------------------------------- utilities
def _index_form(dfa):
    """Convert labels to indices 0..n-1.  trans[i][k] = target index or -1."""
    idx = {s: i for i, s in enumerate(dfa.states)}
    trans = [[idx[dfa.delta[s][a]] if a in dfa.delta[s] else -1
              for a in dfa.alphabet] for s in dfa.states]
    return idx, trans


def _reverse(trans, n, k):
    """Reversed transitions: rev[t][a] = list of states p with delta(p,a)=t."""
    rev = [[[] for _ in range(k)] for _ in range(n)]
    for p in range(n):
        for a in range(k):
            t = trans[p][a]
            if t >= 0:
                rev[t][a].append(p)
    return rev


def _backward_bfs(rev, sources, n, k):
    """Breadth-first search on the reversed DFA, started from `sources`.

    Returns depth[s] = length of the shortest word that leads from s to one
    of the sources, or -1 when no source can be reached.
    """
    depth = [-1] * n
    queue = deque(sources)
    for s in sources:
        depth[s] = 0
    while queue:
        u = queue.popleft()
        for a in range(k):
            for p in rev[u][a]:
                if depth[p] < 0:
                    depth[p] = depth[u] + 1
                    queue.append(p)
    return depth


def _first_symbol(trans, depth, n, k):
    """Canonical symbol of the shortest path: the smallest symbol whose target
    is one step closer.  (The paper stores a symbol of the shortest path as
    part of the backward depth information; taking the lexicographically
    smallest one makes it the same for equivalent states.)"""
    sym = [-1] * n
    for p in range(n):
        if depth[p] > 0:
            for a in range(k):
                t = trans[p][a]
                if t >= 0 and depth[t] == depth[p] - 1:
                    sym[p] = a
                    break
    return sym


def backward_depths(dfa, targets):
    """Public helper: backward depth of every state to the set `targets`.

    Returns {state: depth}; depth is -1 if the targets cannot be reached.
    """
    idx, trans = _index_form(dfa)
    n, k = len(dfa.states), len(dfa.alphabet)
    rev = _reverse(trans, n, k)
    depth = _backward_bfs(rev, [idx[t] for t in targets], n, k)
    return {s: depth[i] for s, i in idx.items()}


def xor_hash(signature):
    """XOR hash of a signature (tuple of block numbers), as in the paper.

    Every (position, block) pair is mixed into a 32-bit number and all the
    numbers are XOR-ed together.
    """
    mask = 0xFFFFFFFF
    h = 0
    for pos, block in enumerate(signature):
        x = ((block + 2) * 2654435761 + pos) & mask   # position and block together
        x = ((x ^ (x >> 15)) * 40503) & mask          # shuffle the bits
        h ^= x
    return h


# ----------------------------------------------------------------- Phase A
def coarse_partition(trans, finals, n, k, mode):
    """Phase A: partition the states by their backward depth information.

    mode "paper":   info(s) = ( (depth, symbol) for every final state t )
    mode "classic": info(s) = ( depth to the nearest final state, )
    States with the same info go to the same block (dictionary = hash table).
    """
    rev = _reverse(trans, n, k)
    if mode == "paper":
        info = [[] for _ in range(n)]
        for t in finals:                       # one BFS per final state
            depth = _backward_bfs(rev, [t], n, k)
            sym = _first_symbol(trans, depth, n, k)
            for s in range(n):
                info[s].append((depth[s], sym[s]))
        keys = [tuple(x) for x in info]
    else:                                      # classic: one multi-source BFS
        depth = _backward_bfs(rev, finals, n, k)
        keys = [(d,) for d in depth]
    table, block = {}, [0] * n
    for s in range(n):
        block[s] = table.setdefault(keys[s], len(table))
    return block


# ----------------------------------------------------------------- Phase B
def refine(trans, block, n, stats):
    """Phase B: refine the blocks with a hash table until nothing changes.

    signature(s) = blocks reached from s by every input symbol.
    States of one block are put in a hash table (XOR hash).  Because two
    different signatures may fall in the same bucket (collision), every
    bucket is inspected by comparing the exact signatures.
    """
    n_blocks = len(set(block))
    while True:
        members_of = defaultdict(list)
        for s in range(n):
            members_of[block[s]].append(s)
        new_block, counter = [0] * n, 0
        for members in members_of.values():
            if len(members) == 1:              # nothing to refine
                new_block[members[0]] = counter
                counter += 1
                continue
            buckets = defaultdict(list)        # the hash table of this block
            for s in members:
                sig = tuple(block[t] if t >= 0 else -1 for t in trans[s])
                buckets[xor_hash(sig) % n].append((s, sig))
            for bucket in buckets.values():
                exact = {}                     # collision inspection
                for s, sig in bucket:
                    exact.setdefault(sig, []).append(s)
                if len(exact) > 1:
                    stats["collisions"] += 1
                for group in exact.values():
                    for s in group:
                        new_block[s] = counter
                    counter += 1
        block = new_block
        if counter == n_blocks:                # no new block -> stop
            return block
        n_blocks = counter
        stats["refine_rounds"] += 1


# ------------------------------------------------------------ build result
class MinResult:
    """Result of minimize(): the new DFA plus information for inspection."""

    def __init__(self, dfa, block_of, blocks, stats):
        self.dfa = dfa            # minimized DFA (states 0..m-1)
        self.block_of = block_of  # old state -> new state
        self.blocks = blocks      # list of blocks (lists of old states)
        self.stats = stats

    @property
    def groups(self):
        """Only the blocks that merged two or more states."""
        return [b for b in self.blocks if len(b) > 1]


def minimize(dfa, mode="paper"):
    """Minimize `dfa` with the backward-depth method. Returns a MinResult."""
    if mode not in ("paper", "classic"):
        raise ValueError("mode must be 'paper' or 'classic'")
    d = dfa.remove_unreachable()               # simplification (see README)
    idx, trans = _index_form(d)
    n, k = len(d.states), len(d.alphabet)
    finals = sorted(idx[s] for s in d.finals)

    stats = {"mode": mode, "original_states": len(dfa.states),
             "reachable_states": n, "refine_rounds": 0, "collisions": 0}
    block = coarse_partition(trans, finals, n, k, mode)
    stats["coarse_blocks"] = len(set(block))
    block = refine(trans, block, n, stats)

    # number the blocks in order of their first state, then build the quotient
    new_id, order = {}, []
    for s in range(n):
        if block[s] not in new_id:
            new_id[block[s]] = len(new_id)
            order.append(s)                    # representative state
    m = len(new_id)
    blocks = [[] for _ in range(m)]
    for s in range(n):
        blocks[new_id[block[s]]].append(d.states[s])
    delta = {}
    for b, rep in enumerate(order):
        delta[b] = {a: new_id[block[trans[rep][ai]]]
                    for ai, a in enumerate(d.alphabet) if trans[rep][ai] >= 0}
    new_finals = {new_id[block[s]] for s in finals}
    new_dfa = DFA(range(m), d.alphabet, delta, new_id[block[idx[d.start]]], new_finals)
    block_of = {d.states[s]: new_id[block[s]] for s in range(n)}
    stats["final_states"] = m
    return MinResult(new_dfa, block_of, blocks, stats)
