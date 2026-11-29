"""F554 (concept K29, option A): GitHub's merge queue for PR mode, `[git] pr_queue`.

A pull request that is approved (or needs no review), has no conflict and no red check is handed to GitHub with
`gh pr merge --auto`: with a merge queue on the main branch it joins the queue, and GitHub batches, runs CI on the
`merge_group` event and merges. The runner still merges nothing: it waits, as for a person's merge, until `gh` says
merged (`pr.landed`). A pull request the queue throws out shows as red CI or a conflict, which `pr_feedback` hands back
to the task as it does now; once that is fixed it is queued again.
"""
from __future__ import annotations

from agent_runner import ci, pr_feedback
from agent_runner import state as S

READY = ('APPROVED', '')  # '': the repo asks no review


def due(rec: dict, got: dict) -> bool:
    """Is `rec`'s open pull request (`got`: what `gh pr view` says) one to put in the merge queue now?"""
    if got.get('state') != 'OPEN' or rec.get('queued') == got.get('headRefOid', '') != '':
        return False
    if str(got.get('reviewDecision') or '') not in READY or got.get('mergeable') == 'CONFLICTING':
        return False
    return not any(c['state'] in pr_feedback.RED for c in pr_feedback.checks(got).values())


def enqueue(rec: dict, got: dict, repo: str, gh: ci.Gh) -> str | None:
    """Put the pull request in GitHub's merge queue when it is due. Returns the head it queued, or None."""
    if not (S.C.pr and S.C.pr_queue and due(rec, got)):
        return None
    r = gh('pr', 'merge', str(rec['number']), '--repo', repo, '--auto')
    if r.returncode:
        why = ((r.stderr or r.stdout).strip().splitlines() or [f'gh exited {r.returncode}'])[-1][:200]
        S.log(f'{rec["key"]}: pull request #{rec["number"]} could not go in the merge queue: {why}')
        return None
    S.log(f'{rec["key"]}: pull request #{rec["number"]} is in the merge queue')
    return got.get('headRefOid', '') or '-'
