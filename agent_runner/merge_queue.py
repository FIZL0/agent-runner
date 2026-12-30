"""Merge queue core: pure logic, no git.

One ordered list of finished tasks. Fixes for a red main and critical
tasks go first, then the rest by finish time. Each entry is tested on
main plus every entry ahead of it (a speculative stack). An entry lands
only when its gate passed and every entry ahead of it has landed. A
failed entry leaves the queue (to be repaired, then requeued at the
back); every entry stacked on it is rebuilt without it, the others keep
their gates. Nothing but this queue holds a merge.
"""

PENDING, TESTING, PASSED = "pending", "testing", "passed"
DOUBT = "doubt"  # B1270: failed on a stack whose entries ahead have not passed yet


class Entry:
    def __init__(self, task, finished, urgent=False, after=()):
        self.task = task
        self.after = tuple(after)     # B1199: its --after tasks; held until on main or ahead
        self.finished = finished
        self.urgent = urgent          # fix for a red main, or critical
        self.state = PENDING
        self.base = None              # tuple of task ids it was tested on
        self.files = ()               # B1330: its own changed files
        self.suites = None            # B1330: suites its gate ran (None: unknown or whole)
        self.failed_suites = ()       # B1330: suites that failed in its gate

    def __repr__(self):
        return f"Entry({self.task!r}, {self.state}, base={self.base})"


class MergeQueue:
    def __init__(self, on_main=None, depth=None):
        self.depth = depth            # B1330: at most this many entries stacked at once (None: no cap)
        self.on_main = on_main or (lambda t: False)  # B1199: is the task's work on main?
        self._on = set()              # after ids seen on main (they stay there)
        self.entries = []             # ordered, never yet landed
        self.landed = []              # task ids, in land order
        self.evicted = []             # task ids out for repair
        self._seq = 0
        self._after = {}              # evicted task -> its after ids, for requeue

    # --- order -------------------------------------------------------
    def add(self, task, finished=None, urgent=False, after=()):
        if any(e.task == task for e in self.entries):
            raise ValueError(f"{task} already queued")
        if task in self.evicted:
            self.evicted.remove(task)
        self._seq += 1
        e = Entry(task, self._seq if finished is None else finished, urgent, after)
        # Insert keeping urgent first, then by finish time; never ahead of
        # an entry already testing or passed (that would drop its gate),
        # so a requeue or late arrival goes behind the running stack.
        pos = len(self.entries)
        for i, o in enumerate(self.entries):
            if o.state != PENDING:
                continue
            if (not o.urgent and e.urgent) or (
                    o.urgent == e.urgent and o.finished > e.finished):
                pos = i
                break
        self.entries.insert(pos, e)
        self._restack(pos)
        return e

    def requeue(self, task, finished=None, urgent=False, after=None):
        """A repaired task comes back at the back of its class."""
        if after is None:
            after = self._after.get(task, ())
        return self.add(task, finished=self._seq + 1 if finished is None
                        else finished, urgent=urgent, after=after)

    # --- holds (B1199) -----------------------------------------------
    def held(self, task):
        """The --after tasks that keep `task` out of the stacks: neither
        landed, on main, nor an unheld entry ahead of it. A ticked box is
        not enough: the dependency's work must be where the gate tests."""
        self._get(task)                # KeyError when it is not queued
        return next(out for t, out in self._holds() if t == task)

    def _holds(self):
        """(task, what holds it) for each entry in order. One pass: an entry
        asks only which ones ahead are unheld (B1315: asking `held` of each
        of them doubled the work with every entry; 35 took over an hour)."""
        ahead = set()
        for e in self.entries:
            out = []
            for a in e.after:
                if a in self.landed or a in self._on or a in ahead:
                    continue
                if self.on_main(a):
                    self._on.add(a)
                    continue
                out.append(a)
            if not out:
                ahead.add(e.task)
            yield e.task, out

    def order(self):
        return [e.task for e in self.entries]

    def ahead(self, task):
        self._get(task)
        out = []
        for t, held in self._holds():
            if t == task:
                break
            if not held:
                out.append(t)
        return tuple(out)

    # --- testing -----------------------------------------------------
    def to_test(self):
        """Entries whose gate should start now, each with its stack."""
        out = []
        n = 0                         # B1330: unheld entries ahead in the window
        for e in self.entries:
            if e.after and self.held(e.task):
                continue
            if self.depth and n >= self.depth:
                break                 # waits until entries ahead land
            n += 1
            if e.state == PENDING:
                e.state = TESTING
                e.base = self.ahead(e.task)
                out.append((e.task, e.base))
        return out

    def _get(self, task):
        for e in self.entries:
            if e.task == task:
                return e
        raise KeyError(task)

    def passed(self, task, base):
        e = self._get(task)
        if e.state == TESTING and e.base == tuple(base):
            e.state = PASSED
        return e.state == PASSED

    def failed(self, task, base, suites=None):
        e = self._get(task)
        if e.state != TESTING or e.base != tuple(base):
            return False              # a stale gate's result: ignore
        if suites:
            e.failed_suites = tuple(suites)
        if any(self._get(t).state != PASSED for t in e.base
               if any(o.task == t for o in self.entries)):
            # B1270: failed on entries ahead not yet passed: the blame waits
            # for them (a failed one restacks it; all passed: confirm()).
            e.state = DOUBT
            return 'wait'
        self._evict(e)
        return True

    def confirm(self):
        """B1270: entries whose stacked failure is now their own (every entry
        ahead in their stack passed) leave the queue; their ids."""
        out = []
        for e in list(self.entries):
            if e.state == DOUBT and all(
                    self._get(t).state == PASSED for t in e.base
                    if any(o.task == t for o in self.entries)):
                self._evict(e)
                out.append(e.task)
        return out

    def _evict(self, e):
        task = e.task
        i = self.entries.index(e)
        del self.entries[i]
        self.evicted.append(task)
        self._after[task] = e.after
        self._keep_passes(e, i)
        self._restack(i)

    def _keep_passes(self, gone, i):
        """B1330: a passed entry behind `gone` keeps its pass (and drops `gone`
        from its stack) when what `gone` touches (its files, the suites it ran
        and that failed) does not overlap the suites the entry behind ran.
        Unknown or whole runs on either side overlap everything."""
        if gone.suites is None:
            return
        hit = set(gone.files) | set(gone.suites) | set(gone.failed_suites)
        for o in self.entries[i:]:
            if (o.state == PASSED and o.base and gone.task in o.base
                    and o.suites is not None and not hit & set(o.suites)):
                o.base = tuple(t for t in o.base if t != gone.task)

    def _restack(self, i):
        """Entries at or behind i whose stack changed are rebuilt."""
        for e in self.entries[i:]:
            if e.state != PENDING and e.base != self.ahead(e.task):
                e.state, e.base = PENDING, None

    # --- landing -----------------------------------------------------
    def land(self):
        """Land every passed entry at the head, in order."""
        out = []
        i = 0
        while i < len(self.entries):
            e = self.entries[i]
            if e.state != PASSED:
                if e.state == PENDING and e.after and self.held(e.task):
                    i += 1            # a held entry is out of the stacks
                    continue
                break
            self.entries.pop(i)
            self.landed.append(e.task)
            out.append(e.task)
            for o in self.entries:   # main now holds e: drop it from bases
                if o.base and o.base[0] == e.task:
                    o.base = o.base[1:]
        if out:
            self._restack(0)          # a held entry may be free now
        return out

    def waits_on(self, task):
        """The entries this one waits on: only those ahead of it."""
        return set(self.ahead(task))
