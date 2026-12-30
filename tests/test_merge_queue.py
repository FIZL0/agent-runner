import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from agent_runner.merge_queue import MergeQueue

fails = 0
def check(name, ok):
    global fails
    print(("ok   " if ok else "FAIL ") + name)
    fails += 0 if ok else 1

q = MergeQueue()
q.add("A", 3); q.add("B", 1); q.add("C", 2, urgent=True)
check("order: urgent first, then finish time", q.order() == ["C", "B", "A"])
t = dict(q.to_test())
check("stacks", t == {"C": (), "B": ("C",), "A": ("C", "B")})

q.passed("A", t["A"])
check("no land before ahead", q.land() == [])
q.passed("C", t["C"])
check("head lands", q.land() == ["C"])
check("base drops landed", q._get("B").base == ())
q.passed("B", ())
check("rest lands in order", q.land() == ["B", "A"])

q = MergeQueue()
for i, n in enumerate("ABCD"):
    q.add(n, i)
t = dict(q.to_test())
q.passed("A", t["A"])
q.failed("B", t["B"])
check("evicted", q.order() == ["A", "C", "D"] and q.evicted == ["B"])
check("A keeps gate", q._get("A").state == "passed")
check("behind rebuilt", [q._get(x).state for x in "CD"] == ["pending"] * 2)
t2 = dict(q.to_test())
check("rebuilt without B", t2 == {"C": ("A",), "D": ("A", "C")})
check("stale result ignored", not q.passed("C", t["C"]))
q.requeue("B")
check("requeue at back", q.order() == ["A", "C", "D", "B"])
check("requeue stack", dict(q.to_test()) == {"B": ("A", "C", "D")})
for x in q.order():
    check("no mutual wait " + x,
          all(x not in q.waits_on(y) for y in q.waits_on(x)))
q.passed("D", t2["D"]); q.passed("C", t2["C"]); q.passed("B", ("A", "C", "D"))
check("all land", q.land() == ["A", "C", "D", "B"])

q = MergeQueue()
q.add("A", 1); q.to_test(); q.add("X", 0, urgent=True)
check("urgent never jumps a running gate", q.order() == ["A", "X"])

# B1199: an entry whose --after task is ticked but not on main is held
main = set()
q = MergeQueue(on_main=main.__contains__)
q.add("F600b", 1, after=("F600a",)); q.add("C", 2)
t = dict(q.to_test())
check("held entry not tested", t == {"C": ()})
q.passed("C", ())
check("held entry does not block landing", q.land() == ["C"])
check("still held", q.to_test() == [])
q.add("F600a", 3)
check("dependency queued behind: held until it is ahead",
      dict(q.to_test()) == {"F600a": ()})
q.passed("F600a", ())
check("dependency lands", q.land() == ["F600a"])
check("released after it lands", q.to_test() == [("F600b", ())])
q = MergeQueue(on_main=main.__contains__)
q.add("X", 1); q.add("Y", 2, after=("X",))
check("dependency ahead in the stack: tested on it",
      dict(q.to_test()) == {"X": (), "Y": ("X",)})
main.add("Z")
q = MergeQueue(on_main=main.__contains__)
q.add("W", 1, after=("Z",))
check("dependency on main: not held", q.to_test() == [("W", ())])

# B1270: B (good) stacked on A (bad) fails first: only A is repaired, B is
# tested again without A and keeps its place
q = MergeQueue()
q.add("A", 1); q.add("B", 2); q.add("C", 3)
t = dict(q.to_test())
q.failed("B", t["B"])
check("B1270: B failing on an untested A is not out", "B" not in q.evicted
      and q.order() == ["A", "B", "C"])
check("B1270: nothing confirmed while A tests", q.confirm() == [])
q.failed("A", t["A"])
check("B1270: A is out", q.evicted == ["A"] and q.order() == ["B", "C"])
t2 = dict(q.to_test())
check("B1270: B tested again without A", t2.get("B") == ())
q.passed("B", ()); q.passed("C", t2["C"])
check("B1270: B lands first", q.land() == ["B", "C"])
# a failure on a stack that then passes is the entry's own
q = MergeQueue()
q.add("A", 1); q.add("B", 2)
t = dict(q.to_test())
q.failed("B", t["B"])
q.passed("A", t["A"])
check("B1270: confirmed once A passed", q.confirm() == ["B"] and q.evicted == ["B"])
check("B1270: A lands", q.land() == ["A"])

# B1315: the holds of a long queue are worked out in one pass (35 entries
# took over an hour when each asked every one ahead again)
import time
q = MergeQueue()
for i in range(200):
    q.add(f"T{i}", i, after=(f"T{i - 1}",) if i % 3 == 1 else ("GONE",) if i % 50 == 49 else ())
t0 = time.monotonic()
t = dict(q.to_test())
check("B1315: a queue of 200 is quick", time.monotonic() - t0 < 5)
held = [f"T{i}" for i in range(200) if q.held(f"T{i}")]
check("B1315: held on what never comes, or on a held entry ahead",
      held == [f"T{i}" for i in range(200) if (i % 3 != 1 and i % 50 == 49)
               or (i % 3 == 1 and (i - 1) % 50 == 49 and (i - 1) % 3 != 1)])
check("B1315: a stack leaves the held ones out",
      t["T199" if "T199" in t else "T198"] == tuple(f"T{i}" for i in range(199 if "T199" in t else 198)
                                                       if f"T{i}" not in held))

# B1330: 20 entries queue, entry 2 fails: at most gates_max re-gate; a
# disjoint passed entry keeps its pass, an overlapping one re-gates
q = MergeQueue()
q.depth = 4
names = [f"E{i}" for i in range(20)]
for i, n in enumerate(names):
    q.add(n, i)
t = dict(q.to_test())
check("B1330: at most depth entries gated at once", len(t) <= 4)
suites = {"E0": ("a",), "E1": ("b",), "E2": ("c",), "E3": ("b",)}
for n in t:
    q._get(n).suites = suites.get(n)
q._get("E1").files = ("x.py",)
for n in ("E0", "E2", "E3"):
    q.passed(n, t[n])
before = {n: q._get(n).state for n in names}
try:
    q.failed("E1", t["E1"], suites=("b",))
except TypeError:
    q.failed("E1", t["E1"])
regated = [n for n in names if n != "E1" and before[n] != "pending" and q._get(n).state == "pending"]
check("B1330: at most depth entries re-gate", len(regated) <= 4)
check("B1330: a disjoint entry keeps its pass", q._get("E2").state == "passed")
check("B1330: an overlapping entry re-gates", q._get("E3").state == "pending")
check("B1330: the disjoint entry lands without a new gate", q.land() == ["E0", "E2"])

sys.exit(1 if fails else 0)
