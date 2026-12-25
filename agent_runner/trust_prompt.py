"""B1217: a hidden slot's session stuck on Claude Code's "trust this folder/repository?" dialog.

Such a session writes no transcript, so the stall clock (watch.stalled) never starts and the slot waits for
ever. The dialog's words in the slot log, after the session's own header, are the sign; the run then ends
the session loudly instead of waiting."""
import re

from agent_runner.state import C

# the dialog's wordings across Claude Code versions ("Trust this repository? <repo>, opened from <worktree>")
SIGNS = re.compile(r'trust\s*this\s*(?:repository|folder|workspace|project)\s*\?|do\s*you\s*trust\s*the\s*files',
                   re.I)
ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07|\x1b.')
TAIL = 64_000  # bytes of the log read: the dialog is drawn at the session's start and redrawn while it waits


def in_text(text: str) -> bool:
    """Does terminal output `text` show the trust dialog?"""
    return bool(SIGNS.search(ANSI.sub('', text)))


def waiting(n: int, sid: str) -> bool:
    """Is slot `n`'s session `sid` showing the trust dialog (its words after the session's header in the log)?"""
    try:
        with open(C.notes(f'slot{n}.log'), 'rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - TAIL))
            text = f.read().decode('utf-8', 'replace')
    except OSError:
        return False
    at = text.rfind(f' {sid}')
    if at < 0:
        return False  # its header is out of the tail: the session got well past startup
    return in_text(text[at:])
