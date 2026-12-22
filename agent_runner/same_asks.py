"""F838: near-identical open questions show as one under Needs you. Two DECIDE (or CONFIRM) items whose questions
read the same once case, punctuation, a bracket of answers and an `(asked …)` stamp are off are folded into the
first: it says which others ask the same, and answering it answers them too (`twins`)."""
from __future__ import annotations

import re

FOLDS = ('DECIDE', 'CONFIRM')


def key(what: str) -> str:
    """The words of question `what` that make it the same question as another."""
    w = re.sub(r'\(asked [^)]*\)', ' ', what)
    w = re.sub(r'\[[^\[\]]*\]', ' ', w)
    return ' '.join(re.sub(r'[^\w\s]', ' ', w.casefold()).split())


def fold(waiting: list) -> list:
    """`waiting` (asks tuples: label, id, concept, what, …) with each later item asking the same as an earlier one
    left out, and the earlier one's question ending '(also asked by D3)'. Shelved ones are never folded."""
    first: dict[tuple[str, str], int] = {}
    also: dict[int, list[str]] = {}
    out: list = []
    for w in waiting:
        if len(w) > 6 and w[0] in FOLDS and not w[6] and (k := key(str(w[3]))):
            if (w[0], k) in first:
                also.setdefault(first[(w[0], k)], []).append(w[1])
                continue
            first[(w[0], k)] = len(out)
        out.append(w)
    for i, ids in also.items():
        w = out[i]
        out[i] = (*w[:3], f'{w[3]} (also asked by {", ".join(ids)})', *w[4:])
    return out


def twins(tid: str, todo) -> list[str]:
    """The other open tasks of `todo` whose question is the same as task `tid`'s (same label)."""
    from agent_runner import plan as P
    items = [a for a in P.asks(todo) if a[0] in FOLDS]
    mine = next((a for a in items if a[1] == tid), None)
    if not mine or not (k := key(mine[3])):
        return []
    return [a[1] for a in items if a[1] != tid and a[0] == mine[0] and key(a[3]) == k]
