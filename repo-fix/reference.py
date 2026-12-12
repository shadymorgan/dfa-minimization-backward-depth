"""reference.py - a simple Hopcroft-style minimizer used ONLY to check the
results of the paper's method in the tests (it is not part of the paper)."""


def hopcroft_blocks(dfa, distinguish_finals=False):
    """Return the partition (list of sets) of the reachable states into
    equivalence classes.

    distinguish_finals=False : textbook DFA (all final states are alike).
    distinguish_finals=True  : every final state is its own class (matches
                               the 'paper' mode of backward_depth_min.py).
    """
    d = dfa.remove_unreachable()
    states, delta = list(d.states), {s: dict(d.delta[s]) for s in d.states}
    if any(a not in delta[s] for s in states for a in d.alphabet):
        sink = "__sink__"                      # complete a partial DFA
        states.append(sink)
        delta[sink] = {}
        for s in states:
            for a in d.alphabet:
                delta[s].setdefault(a, sink)
    finals = set(d.finals)
    non_final = set(states) - finals
    if distinguish_finals:
        partition = [{f} for f in finals]
    else:
        partition = [set(finals)] if finals else []
    if non_final:
        partition.append(non_final)
    work = [set(b) for b in partition]
    inverse = {a: {} for a in d.alphabet}      # inverse[a][t] = {s : delta(s,a)=t}
    for s in states:
        for a in d.alphabet:
            inverse[a].setdefault(delta[s][a], set()).add(s)
    while work:
        splitter = work.pop()
        for a in d.alphabet:
            pre = set()
            for t in splitter:
                pre |= inverse[a].get(t, set())
            new_partition = []
            for block in partition:
                inside, outside = block & pre, block - pre
                if inside and outside:
                    new_partition += [inside, outside]
                    if block in work:
                        work.remove(block)
                        work += [inside, outside]
                    else:
                        work.append(min(inside, outside, key=len))
                else:
                    new_partition.append(block)
            partition = new_partition
    return partition
