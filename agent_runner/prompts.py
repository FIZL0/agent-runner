"""F855: checks the runner can do itself never go to Needs you.

The words agents get about where a check that looks like it needs a person runs on this machine instead, and the
refusal `done --blocked "CONFIRM: …"` gives when the check names a phone, Windows or run behaviour without saying
what was tried here first."""
import re

SELF_CHECK_HINT = (
    'Try the check on this machine first: phone checks on the iOS simulator (iFizBox tools/ui-sim.sh over '
    'ssh omarchy-desktop) or headless Chromium at 390 px with touch emulation (`run shot <url> --width 390`); '
    'Windows checks under Wine or a fake platform layer; merge-queue and run behaviour from the run logs or a '
    'scratch run. Only what truly needs a person (a login, real hardware nothing can fake) may ask, and the ask '
    'says what was tried.')

# What the simulator, Chromium, Wine or a scratch run can stand in for.
_FAKEABLE = re.compile(r'\b(i?phone|ipad|ios|mobile|android|touch|tap|safari|390\s*px|windows|win(32|64)|\.exe|'
                       r'merge[- ]queue|merges?|the run (page|app|loop)|runner home|slot)\b', re.I)
_TRIED = re.compile(r'\b(tried|attempted)\b.{0,80}\b(simulator|ui-sim|chromium|headless|run shot|wine|scratch run|'
                    r'run logs?|fake)\b', re.I | re.S)
_PERSON_ONLY = re.compile(r'\b(log ?in|sign ?in|2fa|password|face ?id|touch ?id|camera|nfc|bluetooth|gps|'
                          r'haptics?|real hardware)\b', re.I)

PHONE_TOOL = re.compile(r'i?phone|ipad|ios\b', re.I)


def confirm_refusal(why: str, prog: str = 'done') -> str | None:
    """Why `done --blocked` refuses this CONFIRM, or None: one the runner can check itself must be tried first."""
    if not re.match(r'\s*CONFIRM:', why or ''):
        return None
    if not _FAKEABLE.search(why) or _TRIED.search(why) or _PERSON_ONLY.search(why):
        return None
    return (f'{prog}: this CONFIRM asks a person for a check the runner can do itself. {SELF_CHECK_HINT} '
            f'Run it, then `done` without --blocked; if it truly needs a person, say what you tried in the line '
            f'("tried the simulator: <what it could not show>"). Nothing ticked.')


def phone_tool(name: str, label: str = '') -> bool:
    """A real phone among the shared tools: its checks run on the simulator, never queued with `needs:` it."""
    return bool(PHONE_TOOL.search(f'{name} {label}'))
