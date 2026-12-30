"""Run.reap (C116): a slot's ended session, split out of loop.py. Plain code with no imports of its own: loop.py rebinds it
into its own namespace (`loop.in_loop`), so every name is looked up in `loop` as before."""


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

