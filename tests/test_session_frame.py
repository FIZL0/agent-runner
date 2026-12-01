"""B883: the session's page fits its terminal again when the font comes late or its box changes size."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import session_frame  # noqa: E402

page = session_frame.with_head(b'<html><head></head><body></body></html>', 'chat-1', 'dark').decode()
fails = []
for want in ('function refit()', 'requestAnimationFrame(refit)', 'new ResizeObserver(', "getElementById('terminal-container')",
             'function remeasure()', "addEventListener('loadingdone',remeasure)", 'document.fonts.ready.then(remeasure)',
             # B950: a resize of its box refits, draws every row again, and in the focused window says it is in use
             'fitting=setTimeout(resized,60)', 'function resized(){refit();', 't.refresh(0,t.rows-1)',
             'mine=parent.document.hasFocus()', 'if(mine){acted=0;active()}'):
    if want not in page:
        fails.append(f'missing in head: {want}')
# B943: activity in the frame types attach.ACTIVE, and attach takes it out and sends its size again
from agent_runner import attach  # noqa: E402
if "encode('0\\x1b]7717;active\\x07')" not in page or "'pointermove','touchstart'" not in page:
    fails.append('the frame does not say its viewer is active')
t = attach.Typed()
if t.feed(b'a' + attach.ACTIVE + b'b') != (b'ab', False) or not t.active:
    fails.append('Typed does not take ACTIVE out')
# B950: the run page reads the screen again once the chat's room changed size
from agent_runner import web as W  # noqa: E402
run_page = W.PAGE.read_text(encoding='utf-8')
for want in ('function feedResized(){', 'new ResizeObserver(feedResized)', 'if(FD.shown&&FD.drawn)feedSee()'):
    if want not in run_page:
        fails.append(f'missing in the run page: {want}')
for f in fails:
    print('FAIL', f)
print('ok' if not fails else f'{len(fails)} failed')
sys.exit(1 if fails else 0)
