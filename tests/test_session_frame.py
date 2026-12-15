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
# B1105: ACTIVE split across two reads is still taken out, and a held partial that is not ACTIVE goes on
for cut in range(1, len(attach.ACTIVE)):  # at 1 the lone Esc goes on at once (it is a key), the rest is taken out
    t = attach.Typed()
    got = t.feed(b'x' + attach.ACTIVE[:cut])[0] + t.feed(attach.ACTIVE[cut:] + b'y')[0]
    if got != (b'x\x1by' if cut == 1 else b'xy') or not t.active:
        fails.append(f'Typed lets ACTIVE split at {cut} through: {got!r}')
t = attach.Typed()
if t.feed(b'\x1b')[0] + t.feed(b'[A')[0] != b'\x1b[A':
    fails.append('Typed loses an escape key that is not ACTIVE')
# B1105: the frame says it is active only once the session has drawn (attach is up, its terminal raw)
if 'if(own||!drew||!sock' not in page:
    fails.append('the frame sends ACTIVE before the attach is up')
# B950: the run page reads the screen again once the chat's room changed size
from agent_runner import web as W  # noqa: E402
run_page = W.PAGE.read_text(encoding='utf-8')
for want in ('function feedResized(){', 'new ResizeObserver(feedResized)', 'if(FD.shown&&FD.drawn)feedSee()'):
    if want not in run_page:
        fails.append(f'missing in the run page: {want}')
# B1167: a new start for the same session ends the ttyd an earlier run page left; one for another session runs on
import subprocess as _sp  # noqa: E402
import tempfile as _tf  # noqa: E402
import time  # noqa: E402
from agent_runner import session_frame as SF  # noqa: E402
if Path('/proc/self/cmdline').exists():
    with _tf.TemporaryDirectory() as kd:
        kh = Path(kd)
        code = 'import time; time.sleep(60)'
        old = _sp.Popen([sys.executable, '-c', code, '-b', '/t/TOK/c22'])
        other = _sp.Popen([sys.executable, '-c', code, '-b', '/t/TOK/c225x'])
        try:
            time.sleep(0.2)
            SF.keep_ttyd('/t/TOK/c22', 'c22', old.pid, kh)
            SF.keep_ttyd('/t/TOK/c2', 'c2', other.pid, kh)  # its command line names /t/TOK/c225x, not /t/TOK/c2
            if SF.end_kept_ttyd('/t/TOK/c22', 'c22', kh) != old.pid:
                fails.append('the kept ttyd of the same session is not ended')
            try:
                old.wait(5)
            except _sp.TimeoutExpired:
                fails.append('the kept ttyd still runs')
            if SF.end_kept_ttyd('/t/TOK/c2', 'c2', kh) or other.poll() is not None:
                fails.append('a ttyd whose address only starts the same was ended')
            if SF.end_kept_ttyd('/t/TOK/c9', 'c9', kh):
                fails.append('a session with nothing kept ended something')
        finally:
            for p in (old, other):
                if p.poll() is None:
                    p.kill()
                p.wait()
for f in fails:
    print('FAIL', f)
print('ok' if not fails else f'{len(fails)} failed')
sys.exit(1 if fails else 0)
