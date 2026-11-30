"""B883: the session's page fits its terminal again when the font comes late or its box changes size."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import session_frame  # noqa: E402

page = session_frame.with_head(b'<html><head></head><body></body></html>', 'chat-1', 'dark').decode()
fails = []
for want in ('function refit()', 'requestAnimationFrame(refit)', 'new ResizeObserver(', "getElementById('terminal-container')",
             'function remeasure()', "addEventListener('loadingdone',remeasure)", 'document.fonts.ready.then(remeasure)'):
    if want not in page:
        fails.append(f'missing in head: {want}')
# B943: activity in the frame types attach.ACTIVE, and attach takes it out and sends its size again
from agent_runner import attach  # noqa: E402
if "encode('0\\x1b]7717;active\\x07')" not in page or "'pointermove','touchstart'" not in page:
    fails.append('the frame does not say its viewer is active')
t = attach.Typed()
if t.feed(b'a' + attach.ACTIVE + b'b') != (b'ab', False) or not t.active:
    fails.append('Typed does not take ACTIVE out')
for f in fails:
    print('FAIL', f)
print('ok' if not fails else f'{len(fails)} failed')
sys.exit(1 if fails else 0)
