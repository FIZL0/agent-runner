"""Run.fill and Run.say_cap (C116): starting the next task in a free slot, split out of loop.py as a mixin."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import signal
import sys
import threading
import time
import traceback
import webbrowser
from contextlib import ExitStack
from pathlib import Path

from agent_runner import agent_hold, brief_arrives, cap_hold, claude_use, exit_hook, fallback as FB, freeze, hooks, settings_live, ci, file_split, gitops, loop_upgrade, no_commits, no_push, plan as P, plansync, plat, pr, shared_tools, stack, stop_now, undo, working_branch
from agent_runner.config import RUNNER, ensure_local, finished_mark, shown_cmd
from agent_runner.done import TESTED
from agent_runner.gitops import missing_remote, push
from agent_runner.state import (alarm, ask_stop, C, clean, clear_stop, commit_plan, default_branch, FORCED, forced,
    git, HIDDEN, IDLE, init, KEYS, KEYS_LOCK, LANDING, log, MERGE, note, PAUSED, plan_rel, plan_text, POWER, queued,
    READING, ROOT, share, SLOTS_DIR, stop_note, STOP_SAID, stopped_by, stopping, WAKE, EV_DEFERRED, EV_DROPPED, EV_IDLE, EV_LEFT, EV_NO_COMMITS, EV_PARKED, EV_RUN_UP,
    EV_STALLED, EV_STOP_ASKED, EV_STOP_BACK, EV_STOPPED, EV_CONTEXT)
from agent_runner.autorelease import auto_release, auto_release_of, AUTO_RELEASE_SEEN, landed_since_release
from agent_runner.brief import no_remote_line
from agent_runner.sched import agent_held, blocked_by_edits, forgive_park, keep_claims, note_committed, open_tasks, PARK_LIMIT, parked_attempts, pick, splitting, tasks
from agent_runner.tools import take_end
from agent_runner.login import retry_held, unlogged
from agent_runner.asks import block_asks, EV_FINISHED, no_slot, park_asked, unblocked_asks
from agent_runner.slots import (adopt, backend, DISK_AT, DISK_SAID, du, free_branch,
    free_gb, GB, hidden_line, HiddenMux, MUX, remote_any, remote_line, REMOTE_URL, resume, save_leftovers,
    single_run, slot_env, slot_shim, SLOTS, start, transcript, trim, unmerged, budget_mark, budgets, SPENT)
from agent_runner import slot_prep  # noqa: E402  (F500)
from agent_runner import stall_act  # noqa: E402  (B907)
from agent_runner import pause_hold  # noqa: E402  (B1001)
from agent_runner import merge_run  # noqa: E402  (F767f)
from agent_runner.slots import worktree  # noqa: E402  (F500)
from agent_runner.teardown import close_page, end_own, PAGE, RUN_LOCK, wait_last_run
from agent_runner.watch import (_account, known_usage, api_down, auto_upgrade, code_start, context_over, cut_off, drop_session_tmp,
    LATEST_SAID,
    end_orphans, memory_watch, queue_cut_off, queue_resume, ask_restart, restart_if_upgraded, resumes, RESUMES_MAX, stalled,
    START_TRIES, state_line, stats, stop_hook, stop_waiter, sweep_tmp, update_watch, upgrade, usage_pct, watch_code, weekly)
from agent_runner.join import EDITED, EDITS_POLL, ELSEWHERE, REMIND_EVERY, TASK_SID, WAITING
from agent_runner.land import drop_wips, idle_line, prune_wips, reopen_landed, REOPENED, retry_reopened, wip_main, no_gate_line
from agent_runner.merge import (AHEAD_BUSY, AHEADS, before_start_fails, FIX_DIRS, FIX_DIRS_LOCK, FIXED, gate_runs,
    HELD, last_words, left_merging, merge)
from agent_runner.control import hand_hook, rc_sweep_start, start_control, start_control_server
from agent_runner.feed import rc_sweep_stop
from agent_runner.loop import capped, backlog_slots, backlog_line, low_disk, lane_pick, cap_stop_detail  # noqa: E402,F401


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

