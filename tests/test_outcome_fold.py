"""F793: Needs you items that wait on the same cause fold into one card."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _check import check, eq, report  # noqa: E402

from agent_runner import outcome_fold, outcome_triage  # noqa: E402


def test_fold():
    a = {'id': 'x1', 'label': 'BLOCKED', 'what': 'BLOCKED: Fix GitHub Actions billing; builds stop', 'title': 'A'}
    b = {'id': 'x2', 'label': 'BLOCKED', 'what': 'BLOCKED: Fix the GitHub Actions billing now', 'title': 'B'}
    c = {'id': 'x3', 'label': 'DECIDE', 'what': 'DECIDE: pick', 'title': 'C'}
    out = outcome_fold.fold_same_cause([a, b, c])
    eq([n['id'] for n in out], ['x1', 'x3'], 'same cause folds')
    eq(out[0]['folded'][0]['id'], 'x2', 'listed under the first')
    check(outcome_triage.folded is outcome_fold.folded, 're-export is the same dict')
    eq(outcome_fold.folded, {'x1': ['x2']}, 'answer ids')


DEVS = {'mac': 'Mac mini', 't490': 'ThinkPad T490'}


def test_device_fold():
    outcome_fold.folded.clear()
    tm = {'id': 'tool-mac', 'label': 'TOOL', 'what': 'Connect Mac mini: 2 tasks wait', 'title': 'Mac mini'}
    um = {'id': 'until-tool:mac', 'label': 'UNTIL', 'what': 'waits for mac', 'title': 'mac'}
    out = outcome_fold.fold_same_cause([tm, um], DEVS)
    eq([n['id'] for n in out], ['tool-mac'], 'tool-mac with until-tool:mac is one card')
    eq(outcome_fold.folded, {}, 'nothing to answer for tool/until ids')
    for order in (0, 1):
        outcome_fold.folded.clear()
        ut = {'id': 'until-tool:t490', 'label': 'UNTIL', 'what': 'waits for t490', 'title': 't490'}
        t48 = {'id': 'T48', 'label': 'BLOCKED', 'title': 'time decryption', 'what': 'BLOCKED: Turn on the ThinkPad '
               'T490 and connect Tailscale, so lumen can time video decryption on it'}
        out = outcome_fold.fold_same_cause([ut, t48] if order else [t48, ut], DEVS)
        eq([n['id'] for n in out], ['T48'], f'T48 leads (order {order})')
        eq([f['id'] for f in out[0]['folded']], ['until-tool:t490'], 'until listed as folded')
        eq(outcome_fold.folded, {}, 'answer reaches T48 alone')
    outcome_fold.folded.clear()
    tm = {'id': 'tool-mac', 'label': 'TOOL', 'what': 'Connect Mac mini', 'title': 'Mac mini'}
    a = {'id': 'A1', 'label': 'BLOCKED', 'what': 'BLOCKED: Plug in the mac; builds wait', 'title': 'a'}
    b = {'id': 'B1', 'label': 'BLOCKED', 'what': 'BLOCKED: Wake the Mac mini so tests run there', 'title': 'b'}
    out = outcome_fold.fold_same_cause([tm, a, b], DEVS)
    eq([n['id'] for n in out], ['A1'], 'two tasks on the mac fold')
    eq(outcome_fold.folded, {'A1': ['B1']}, 'answer passes to the folded task, not tool-')
    outcome_fold.folded.clear()
    keep = [{'id': 'tool-mac', 'label': 'TOOL', 'what': 'Connect Mac mini', 'title': 'm'},
            {'id': 'C1', 'label': 'CONFIRM', 'what': 'CONFIRM: turn on the mac and look at the build', 'title': 'c'},
            {'id': 'D1', 'label': 'DECIDE', 'what': 'DECIDE: connect the mac or the t490?', 'title': 'd'},
            {'id': 'L1', 'label': 'BLOCKED', 'what': 'BLOCKED: Log in to Xcode on the mac; signing fails', 'title': 'l'}]
    eq([n['id'] for n in outcome_fold.fold_same_cause(keep, DEVS)], ['tool-mac', 'C1', 'D1', 'L1'], 'edges stay apart')


def test_next_try_fold():
    """B1202: iFizBox's B698 (a Next try of B695) and outcome-B695 ask the same check: one item, a short title."""
    outcome_fold.folded.clear()
    o = {'id': 'outcome-B695', 'label': 'OUTCOME', 'what': 'Ended with a check skipped',
         'title': 'Check: Add Tweaks Chromium check'}
    t = {'id': 'B698', 'label': 'CONFIRM', 'what': 'CONFIRM: run the Add Tweaks Chromium check',
         'title': 'Next try at Next try at Run the check Add Tweaks Chromium check skipped (B690) skipped (B695): '
                  'run it on Chromium. Check: Add Tweaks Chromium check'}
    out = outcome_fold.fold_same_cause([o, t], DEVS)
    eq([n['id'] for n in out], ['B698'], 'shows once')
    eq(out[0]['title'], 'Add Tweaks Chromium check', 'short plain title')
    eq(outcome_fold.folded, {'B698': ['outcome-B695']}, 'its answer closes the outcome card too')
    eq(outcome_fold.plain_title('B695 Fix: tweaks list in Chromium (3fa9c21)'), 'Fix: tweaks list in Chromium',
       'commit-style title loses id and hash')
    eq(outcome_fold.plain_title('Next try at Run the check T167 boots skipped (T169): idea'), 'T167 boots', 'nested')


if __name__ == '__main__':
    sys.exit(report([test_fold, test_device_fold, test_next_try_fold]))
