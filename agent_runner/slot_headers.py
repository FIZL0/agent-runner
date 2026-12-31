"""B1319: one shared index of the `=== ` header lines of each slot log.

It remembers the byte offset read to and reads only what was appended since; a replaced
or shorter file is read again from the start; a half-written last line waits for its newline."""
from __future__ import annotations

import os
import re
import threading

HEADER = re.compile(r'^=== (\S+) (\S+) (?:session|resume|woken) (\S+)')

_lock = threading.Lock()
_index: dict[str, dict] = {}  # path -> {'ino', 'off', 'heads': [(when, tid, sid, kind)]}
bytes_read = 0  # for tests: bytes read from slot logs in all


def headers(path) -> list[tuple[str, str, str, str]]:
    """(when, tid, sid, kind) of every header line in the log at `path`, oldest first; [] when missing."""
    global bytes_read
    key = str(path)
    try:
        st = os.stat(key)
    except OSError:
        with _lock:
            _index.pop(key, None)
        return []
    with _lock:
        e = _index.get(key)
        if e is None or e['ino'] != (st.st_dev, st.st_ino) or st.st_size < e['off']:
            e = _index[key] = {'ino': (st.st_dev, st.st_ino), 'off': 0, 'heads': []}
        if st.st_size > e['off']:
            try:
                with open(key, 'rb') as f:
                    f.seek(e['off'])
                    data = f.read(st.st_size - e['off'])
            except OSError:
                return list(e['heads'])
            bytes_read += len(data)
            end = data.rfind(b'\n') + 1
            for raw in data[:end].split(b'\n'):
                if raw.startswith(b'=== '):
                    line = raw.decode('utf-8', 'replace')
                    if m := HEADER.match(line):
                        kind = line.split()[3]
                        e['heads'].append((m.group(1), m.group(2), m.group(3), kind))
            e['off'] += end
        return list(e['heads'])
