"""F693: Runner Home's trusted networks field: view and edit the registry's `trusted_networks` (networks let in
without the key) from Home's page. Saving goes through `home.trust_change`, the code `home trust add|remove` uses.

GET /trusted lists them; POST /trusted {"networks": [...]} makes the list that, checking every entry first (nothing
is saved when one is no network). Only with Home's key: not from a trusted network alone, nor a signed-in device."""
from __future__ import annotations

from agent_runner import trust


def trusted_rows(nets: list) -> list:
    """Each network and what is wrong with it ('' when it is one)."""
    return [{'name': n, 'problem': trust.network_problem(n)} for n in nets]


def save_trusted(want) -> tuple[bool, str, list]:
    """Make the trusted list `want`: (ok, words, the list now). All entries are checked before any change."""
    from agent_runner.home import load_registry, trust_change
    if not isinstance(want, list) or not all(isinstance(n, str) for n in want):
        return False, 'networks must be a list of names', load_registry()['trusted_networks']
    names = list(dict.fromkeys(n.strip() for n in want if n.strip()))
    if bad := [p for n in names if (p := trust.network_problem(n))]:
        return False, '; '.join(bad), load_registry()['trusted_networks']
    had = load_registry()['trusted_networks']
    said = []
    for n in had:
        if n not in names:
            said.append(trust_change('remove', n)[1])
    for n in names:
        if n not in had:
            ok, out = trust_change('add', n)
            if not ok:
                return False, out, load_registry()['trusted_networks']
            said.append(out)
    return True, ' · '.join(said) or 'No change', load_registry()['trusted_networks']


def trusted_route(handler, method: str, path: str) -> bool:
    """Answer /trusted on Home's handler (already past the key check). True when answered."""
    if path != '/trusted':
        return False
    from agent_runner.home import load_registry
    if handler.keyless or handler.signed_in:
        handler.send(403, {'ok': False, 'out': 'Changing trusted networks needs the key: open the link '
                           '`agent-runner home status` prints (…/?t=TOKEN)'})
        return True
    if method == 'GET':
        handler.send(200, {'ok': True, 'networks': trusted_rows(load_registry()['trusted_networks'])})
        return True
    if method != 'POST':
        return False
    import json
    try:
        req = json.loads(handler.body() or b'{}')
    except ValueError as e:
        handler.send(400, {'ok': False, 'out': f'bad request: {e}'})
        return True
    ok, out, nets = save_trusted(req.get('networks') if isinstance(req, dict) else None)
    handler.send(200, {'ok': ok, 'out': out, 'networks': trusted_rows(nets)})
    return True
