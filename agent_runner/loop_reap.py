"""Run.reap (C116): a slot's ended session, split out of loop.py as a mixin."""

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
from agent_runner.loop import not_attempt, size_retry  # noqa: E402,F401


class ReapMixin:
    def reap(self, n: int) -> bool:
        """The slot's session ended: queue its resume if it was cut off (True: nothing more this tick), else
        save what it left and merge its task."""
        procs, r, branch = self.procs, self.r, self.branch
        if n in procs and not plat.alive(procs[n][0]):
            brief_arrives.check(procs, self.running)  # B775: it may have ended since `top` looked
            (pid, sid, since), task = procs.pop(n), self.running.pop(n)
            if over := context_over(sid, r.get('context_warn')):  # F25: soft only, the exit line says it
                log(f'slot {n}: {task[0]} exited ({stats(sid)}); {task[0]} {over[0]}', kind=EV_CONTEXT,
                    tid=task[0], **over[1])
            else:
                log(f'slot {n}: {task[0]} exited ({stats(sid)})')
            end_orphans()
            if backend().report_exit and (said := last_words(sid)):
                log(f'slot {n}: {task[0]} {r["backend"]}: {said[:500]}')
            from agent_runner import containers
            containers.stop_run(n)  # B1248a: the slot's containers end with it
            exit_hook.start(n)  # B801: the slot is held until it has ended
            end = take_end(n, C)  # F102: the agent's `run finish` or `run ask`
            if end.get('how') == 'finish':
                log(f'slot {n}: {task[0]} finished: {end.get("text", "")[:300]}', EV_FINISHED, task[0],
                    summary=end.get('text', ''))
            waits = shared_tools.park_end(n, task[0], sid, end)  # F168: not tried: it goes on by itself
            if waits or end.get('how') == 'ask' and end.get('tid') == task[0] and \
                    park_asked(n, task[0], sid, end.get('text', ''), branch):
                self.tried |= set() if waits else {task[0]}
                self.free_at[n] = dt.datetime.now() + dt.timedelta(seconds=self.pause)
                return False
            if n <= self.slots and not ((m := finished_mark(n)) and m.exists()) and \
                    (fb := FB.fallback_due(task[0], sid)):  # F106g: it hit a cap; the chain names where it goes on
                FB.queue_fallback(task[0], n, sid, fb[1], fb[0])
                log(f'slot {n}: {task[0]} stopped because {fb[1]}; it goes on in this slot with {fb[0]}, '
                    f'the next in [models] fallback')
                return True
            from agent_runner import model_check  # B1201: a model it cannot use: on the default, not Needs you
            if n <= self.slots and (mr := model_check.retry_due(task[0], sid, FB.session_model(sid), C)):
                FB.queue_fallback(task[0], n, sid, mr[1], mr[0])
                log(f'slot {n}: {task[0]} stopped because {mr[1]}; it goes on in this slot with {mr[0]}')
                return True
            from agent_runner import slot_oom
            if (oom := slot_oom.ended(n, task[0])) and n <= self.slots:  # F810: killed for memory
                log(f'slot {n}: {task[0]} {oom[1]}', tid=task[0])
                if oom[0] == 'resume':
                    queue_resume(task[0], n, sid, oom[1])
                    log(f'slot {n}: {task[0]} resumes in this slot')
                    return True
                if slot_oom.block(task[0], oom[1], branch):
                    log(f'slot {n}: {task[0]} blocked: {oom[1]} {slot_oom.OOM_MAX} times')
                else:  # the plan is busy now: it resumes, and its next kill tries the block again
                    queue_resume(task[0], n, sid, oom[1])
                    return True
            if (why := cut_off(sid) or cap_hold.suspended_why(task[0])) and n <= self.slots:
                if resumes(n, sid) < RESUMES_MAX:
                    # its worktree stays as the session left it, on task/<ID>: the resume goes on there
                    queue_resume(task[0], n, sid, why)
                    log(f'slot {n}: {task[0]} was cut off ({why}); it resumes in this slot once the API answers')
                    return True
                log(f'slot {n}: {task[0]} was cut off again ({why}) after {RESUMES_MAX} resumes; '
                    f'taken as ended')
            drop_session_tmp(sid)  # ended for good: a resume (above) keeps its scratchpad
            if saved := save_leftovers(d := SLOTS_DIR / f's{n}', task[0], branch):
                clean(d)  # saved: the next start finds the slot clean
            from agent_runner import leftover_retry
            if not not_attempt(task[0], branch) and not size_retry(task[0], branch) and \
                    not leftover_retry.again(task[0], saved):  # F780
                self.tried.add(task[0])  # one attempt per run: ticked, blocked or failed, a human looks next
            git('checkout', '-q', '--detach', cwd=SLOTS_DIR / f's{n}')
            self.merge_in(task[0], n, sid)
            self.free_at[n] = dt.datetime.now() + dt.timedelta(seconds=self.pause)
        return False

