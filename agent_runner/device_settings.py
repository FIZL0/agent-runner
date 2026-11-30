"""F575: show and set this device's settings, the device file (`config.device_file`, ~/.config/agent-runner/runner.toml)
laid over every project's runner.toml on this device. Used by `run settings --device` and the run page's Settings."""
from __future__ import annotations

import os
import re
import sys
import tomllib
from pathlib import Path


def device_path() -> Path:
    """Where the device file is, or would be once a value is set."""
    return Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'agent-runner' / 'runner.toml'


def device_values() -> list[dict]:
    """Each value the device file sets: {table, key, value}, in file order."""
    f = device_path()
    if not f.is_file():
        return []
    data = tomllib.loads(f.read_text(encoding='utf-8'))
    return [{'table': t, 'key': k, 'value': v} for t, keys in data.items() if isinstance(keys, dict) for k, v in keys.items()]


def _literal(text: str) -> str:
    """`text` as a TOML value: itself when it reads as one (a number, true, a quoted string, a list), else a string."""
    try:
        tomllib.loads(f'v = {text}')
        return text.strip()
    except tomllib.TOMLDecodeError:
        return '"' + text.replace('\\', '\\\\').replace('"', '\\"') + '"'


def set_device(name: str, text: str) -> Path:
    """Write `table.key` = `text` into the device file (made when missing), other lines kept as they are."""
    table, _, key = name.partition('.')
    if not table or not re.fullmatch(r'[A-Za-z0-9_-]+', key or '') or not re.fullmatch(r'[A-Za-z0-9_-]+', table):
        raise ValueError(f'a setting is named table.key, as run.home: {name!r}')
    f = device_path()
    lines = f.read_text(encoding='utf-8').splitlines() if f.is_file() else []
    line, at, end = f'{key} = {_literal(text)}', None, None
    for i, ln in enumerate(lines):
        head = re.match(r'\s*\[([^\[\]]+)\]\s*(#.*)?$', ln)
        if head:
            if at is not None and end is None:
                end = i
            if head.group(1).strip() == table:
                at = i
        elif at is not None and end is None and re.match(rf'\s*{re.escape(key)}\s*=', ln):
            lines[i] = line
            break
    else:
        if at is None:
            lines += ([''] if lines and lines[-1].strip() else []) + [f'[{table}]', line]
        else:
            end = len(lines) if end is None else end
            while end > at + 1 and not lines[end - 1].strip():
                end -= 1
            lines.insert(end, line)
    out = '\n'.join(lines) + '\n'
    tomllib.loads(out)  # never write a file that does not read
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(out, encoding='utf-8')
    return f


def unset_device(name: str) -> Path:
    """F591: take `table.key` out of the device file; other lines kept as they are."""
    table, _, key = name.partition('.')
    f = device_path()
    lines = f.read_text(encoding='utf-8').splitlines() if f.is_file() else []
    at = False
    for i, ln in enumerate(lines):
        head = re.match(r'\s*\[([^\[\]]+)\]\s*(#.*)?$', ln)
        if head:
            at = head.group(1).strip() == table
        elif at and re.match(rf'\s*{re.escape(key)}\s*=', ln):
            del lines[i]
            out = '\n'.join(lines) + '\n'
            tomllib.loads(out)
            f.write_text(out, encoding='utf-8')
            break
    return f


def device_report(root: Path | None) -> dict:
    """The device file's values, each with where the value in force at `root` comes from (config.setting_sources)."""
    src: dict = {}
    if root:
        from agent_runner import config as CF
        try:
            src = CF.setting_sources(root)
        except (SystemExit, OSError):
            src = {}
    vals = device_values()
    for v in vals:
        v['source'] = src.get((v['table'], v['key']), 'device')
    return {'file': str(device_path()), 'values': vals}


def cmd_device(rest: list[str], root: Path | None) -> int:
    """`settings --device` lists the device file; `settings --device set <table.key> <value>` writes one."""
    if rest[:1] == ['set']:
        if len(rest) != 3:
            print('usage: settings --device set <table.key> <value>', file=sys.stderr)
            return 2
        try:
            f = set_device(rest[1], rest[2])
        except (ValueError, tomllib.TOMLDecodeError) as e:
            print(f'Not set: {e}', file=sys.stderr)
            return 2
        print(f'{rest[1]} set in {f}')
        return 0
    if rest:
        print('usage: settings --device [set <table.key> <value>]', file=sys.stderr)
        return 2
    try:
        r = device_report(root)
    except tomllib.TOMLDecodeError as e:
        print(f'{device_path()} does not read: {e}', file=sys.stderr)
        return 1
    print(f'# This device: {r["file"]}' + ('' if r['values'] else ' (nothing set)'))
    for v in r['values']:
        over = '' if v['source'] == 'device' else f'   # in force here: {v["source"]}'
        print(f'{v["table"]}.{v["key"]} = {_show(v["value"])}{over}')
    return 0


def _show(v) -> str:
    if isinstance(v, bool):
        return 'true' if v else 'false'
    return f'"{v}"' if isinstance(v, str) else str(v)
