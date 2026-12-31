"""Run.fill and Run.say_cap (C116): starting the next task in a free slot, split out of loop.py.

Plain code with no imports of its own: loop.py rebinds these functions into its own namespace (`loop.in_loop`),
so every name here is looked up in `loop` as before, and what a test or `state.share` sets on `loop` reaches them."""


class FillMixin:
    def say_cap(self, w: str, own: str = '') -> None:
        """The usage-cap alarm, once each time a cap is reached. `own`: the tasks it holds alone (B791)."""
        if not self.cap_said:
            alarm(*claude_use.cap_alarm(w, own, cap_stop_detail()))
            self.cap_said = True

    def fill(self, n: int) -> None:
        """Start the next task in the free slot, unless one of the holds below stops it."""
        procs, running, slots, r = self.procs, self.running, self.slots, self.r
        from agent_runner import machine_budget as MB  # F859: the machine's io and memory pressure, over all runs
        live = len(procs) + sum(t.is_alive() for t in self.merging)
        MB.note(str(C.root), live)  # before any hold below, so other runs see this run's count fresh
        if stopping():  # said once, with how many are left, by stop_note at the top of the tick
            return
        if PAUSED[0] or agent_held():  # B764c: never another agent instead
            return
        self.tried.difference_update(retry_held())  # F106e: held back for a login, not blocked yet: again
        own = claude_use.own_waiting(self)  # B791: these alone are held
        if cap_hold.end_force_at_reset(FORCED, known_usage() or {}, time.time()):  # F879
            log('force ended: the weekly usage has reset, so the usage caps hold new tasks again')
        w, held = capped(FORCED[0], bool(own)), frozenset()
        skip = set()  # F468: while the caps hold, every task but those `force ID` lets through
        if w is None:
            self.cap_said = self.cap_fell = False
        elif C.fallback or own or FB.multi():  # F503: another login takes them
            held = FB.USAGE_HELD  # F142: new tasks start down the chain instead
        elif cap_hold.FORCE_IDS:
            skip = cap_hold.only_forced(open_tasks(self.branch), cap_hold.FORCE_IDS)
        else:
            self.say_cap(w)
            return
        behind = len(self.held_merges) + sum(t.is_alive() for t in self.merging)
        allowed = backlog_slots(slots, behind)
        if allowed != self.held_said:
            log(backlog_line(slots, allowed, behind))
            self.held_said = allowed
        if allowed < slots and sum(m <= slots for m in procs) >= allowed:
            return
        if api_down(self.stall_said):
            return
        if low_disk([m for m in range(1, slots + 1) if m not in procs and m not in self.waiting
                     and m not in self.foreign]) or shared_tools.low_memory():
            return
        if MB.hold(str(C.root), live, float(C.run.get('pressure_limit', MB.DEFAULT_LIMIT) or 0), say=log):
            return
        if r['before_start'] and before_start_fails():
            if 'before_start' not in self.stall_said:
                self.stall_said.add('before_start')
                log(f'`{r["before_start"]}` fails: no new session starts until it passes')
                print('\a', end='', flush=True)
            return
        self.stall_said.discard('before_start')
        passed, no_api = claude_use.passed_over(self, own, held)
        task = pick(running, self.tried | passed | no_api | skip, self.branch, claim=True) or (None if skip else file_split.no_task(self, held and not own))  # F200b
        if not task and not skip:  # F732a: then each lane's queue, on its own branch
            task = lane_pick(running, self.tried | passed | no_api, self.branch, claim=True)
        if skip and not task:  # F468: no forced task may start now: the caps hold the rest
            self.say_cap(w)
            return
        if not task and passed and not self.cap_said and \
                (t := pick(running, self.tried, self.branch)) and t[0] in passed:
            self.say_cap(w, t[0] if own else '')  # F142: only the cap holds it: no provider in the chain is free for it
        if task:
            if unlogged(task[0], self.branch, self.model):  # F106e: its provider has no login: Needs you
                plansync.release(C, task[0])
                self.tried.add(task[0])  # the next pick takes another; an unblock or retry_held puts it back
                return
            if held and not self.cap_fell and (not own or task[0] in own):
                log(f'{w}: {"tasks on a claude model" if own else "new tasks"} start on the first free provider in [models] fallback until the reset')
                self.cap_fell = True
            from agent_runner import combine  # F531
            mates = [] if self.once else combine.partners(task, running, self.tried | passed | no_api | skip, self.branch)
            if p := start(n, task, self.branch, self.model, self.idle, slots, held=held, **({'mates': mates} if mates else {})):
                procs[n], running[n] = p, task
                if mates:  # F531
                    log(f'slot {n}: {task[0]} combined with {", ".join(t[0] for t in mates)}: they edit the same '
                        f'files, so one session does them in turn, each done under its own id')
                cap_hold.FORCE_IDS.discard(task[0])  # F468: forced once, for this start
                if self.once:  # one task: nothing new starts, and the run exits once it has merged
                    ask_stop('once')
                if self.idle_said:
                    log(f'run busy: new work ({task[0]})')
                    self.idle_said = False
            else:
                self.failed_starts[task[0]] = self.failed_starts.get(task[0], 0) + 1
                plansync.release(C, task[0])  # this start failed; another attempt can claim it
                for t in mates:  # F531
                    plansync.release(C, t[0])
                if self.failed_starts[task[0]] >= START_TRIES:
                    self.tried.add(task[0])
                else:  # a terminal that was slow to open, or an agent that failed once: again later
                    log(f'slot {n}: {task[0]} will be tried again in {self.pause} s')
                    self.free_at[n] = dt.datetime.now() + dt.timedelta(seconds=self.pause)

