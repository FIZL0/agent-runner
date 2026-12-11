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


class Entry:
    def __init__(self, task, finished, urgent=False):
        self.task = task
        self.finished = finished
        self.urgent = urgent          # fix for a red main, or critical
        self.state = PENDING
        self.base = None              # tuple of task ids it was tested on

    def __repr__(self):
        return f"Entry({self.task!r}, {self.state}, base={self.base})"


class MergeQueue:
    def __init__(self):
        self.entries = []             # ordered, never yet landed
        self.landed = []              # task ids, in land order
        self.evicted = []             # task ids out for repair
        self._seq = 0

    # --- order -------------------------------------------------------
    def add(self, task, finished=None, urgent=False):
        if any(e.task == task for e in self.entries):
            raise ValueError(f"{task} already queued")
        if task in self.evicted:
            self.evicted.remove(task)
        self._seq += 1
        e = Entry(task, self._seq if finished is None else finished, urgent)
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

    def requeue(self, task, finished=None, urgent=False):
        """A repaired task comes back at the back of its class."""
        return self.add(task, finished=self._seq + 1 if finished is None
                        else finished, urgent=urgent)

    def order(self):
        return [e.task for e in self.entries]

    def ahead(self, task):
        ids = self.order()
        return tuple(ids[:ids.index(task)])

    # --- testing -----------------------------------------------------
    def to_test(self):
        """Entries whose gate should start now, each with its stack."""
        out = []
        for e in self.entries:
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

    def failed(self, task, base):
        e = self._get(task)
        if e.state != TESTING or e.base != tuple(base):
            return False              # a stale gate's result: ignore
        i = self.entries.index(e)
        del self.entries[i]
        self.evicted.append(task)
        self._restack(i)
        return True

    def _restack(self, i):
        """Entries at or behind i whose stack changed are rebuilt."""
        for e in self.entries[i:]:
            if e.state != PENDING and e.base != self.ahead(e.task):
                e.state, e.base = PENDING, None

    # --- landing -----------------------------------------------------
    def land(self):
        """Land every passed entry at the head, in order."""
        out = []
        while self.entries and self.entries[0].state == PASSED:
            e = self.entries.pop(0)
            self.landed.append(e.task)
            out.append(e.task)
            for o in self.entries:   # main now holds e: drop it from bases
                if o.base and o.base[0] == e.task:
                    o.base = o.base[1:]
        return out

    def waits_on(self, task):
        """The entries this one waits on: only those ahead of it."""
        return set(self.ahead(task))
