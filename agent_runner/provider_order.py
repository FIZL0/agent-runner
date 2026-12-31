"""F891: the provider order, `[models] order` and `[models] move_on`.

`order` lists the providers with a login (claude, copilot, codex, antigravity, ...) in the order to use them; with
`move_on` true a task whose provider hits its plan limit goes on with the next logged-in provider in the order, on
the same tier (opus, sonnet, haiku through config.TIERS), and new tasks go back to the first once its limit resets
(fallback.py does the moving and the going back). It builds on `[models] fallback`: an explicit fallback chain
wins; with none, the order fills it. A provider with no login is skipped. `move_on` false: tasks wait.
"""
from __future__ import annotations

import time

TIER_NAMES = ('opus', 'sonnet', 'haiku')
_LOGIN_CACHE: dict[str, tuple[float, bool]] = {}
LOGIN_TTL = 300  # s a provider's login check is kept (antigravity's runs a program)


def check_order(order) -> list[str]:
    """`[models] order` as a list of provider names; refuses (SystemExit) anything else or a repeat."""
    if not isinstance(order, list) or not all(isinstance(p, str) and p.strip() for p in order):
        raise SystemExit(f'agent-runner: [models] order is a list of provider names ("claude", "copilot"), '
                         f'not {order!r}')
    out = [p.strip() for p in order]
    if len(set(out)) != len(out):
        raise SystemExit(f'agent-runner: [models] order names a provider twice: {order!r}')
    return out


def check_move_on(v) -> bool:
    if not isinstance(v, bool):
        raise SystemExit(f'agent-runner: [models] move_on must be true or false, not {v!r}')
    return v


def has_login(provider: str, providers: dict) -> bool:
    """`provider` has a login on this machine (kept LOGIN_TTL s)."""
    hit = _LOGIN_CACHE.get(provider)
    if hit and time.time() - hit[0] < LOGIN_TTL:
        return hit[1]
    from agent_runner import login
    try:
        ok = bool(login.login_of(provider, providers)[0])
    except Exception:  # a check that fails counts as no login: the provider is skipped
        ok = False
    _LOGIN_CACHE[provider] = (time.time(), ok)
    return ok


def tier_of(model: str) -> str:
    """The tier ('opus', 'sonnet', 'haiku') a model name stands for; 'opus' when it names none."""
    low = model.lower()
    return next((t for t in TIER_NAMES if t in low), 'opus')


def chain(order: list[str], tier: str, settle, logged_in) -> list[str]:
    """The fallback chain the order makes: each logged-in provider's model on `tier`, settled by `settle`
    (config.Config.settle); a provider with no login, or one `settle` refuses, is skipped."""
    out = []
    for p in order:
        if not logged_in(p):
            continue
        try:
            out.append(settle(tier if p == 'claude' else f'{p}:{tier}', f'[models] order {p}'))
        except SystemExit:
            continue
    return out


def fill_fallback(code: str, settle, providers: dict, order: list[str], move_on: bool,
                  given_fallback: list) -> list[str] | None:
    """The chain config takes as `[models] fallback` when it is unset and the switch is on, on the tier of the
    `code` role's model; None to keep the given one."""
    if given_fallback or not move_on or not order:
        return None
    return chain(order, tier_of(str(code or 'opus')), settle, lambda p: has_login(p, providers))


def rows(order: list[str], logins: list[dict]) -> list[dict]:
    """The Settings list: every provider (`logins`: agents_here.providers rows), the ordered ones first in their
    order, each {'name', 'on': has a login, 'cmd': what logs it in}."""
    by = {r['name']: r for r in logins if r.get('name')}
    names = [p for p in order if p in by] + [p for p in by if p not in order]
    return [{'name': n, 'on': by[n].get('state') in ('in', 'none', 'unchecked'), 'cmd': by[n].get('cmd', '')}
            for n in names]
