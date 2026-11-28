"""F521: Talk installs the computer's voice (Kokoro) or Recorded mode (Whisper) on the run's machine, from the page.

One install at a time per engine, in a thread; the page polls its state (lines written so far, the error, done)."""
from __future__ import annotations

import subprocess as sp
import threading
from typing import Callable

ENGINES = ('kokoro', 'whisper')
LINES_MAX = 20


def _run(engine: str, out: Callable[[str], None]) -> None:
    from agent_runner import recorded, speech
    if engine == 'whisper':
        recorded.install(out=out)
    else:
        speech.install(engine, out=out)


class Installs:
    """The installs this run's page started: {engine: {'running', 'done', 'error', 'lines'}}."""

    def __init__(self, runner: Callable[[str, Callable[[str], None]], None] = _run):
        self.runner, self.lock, self.state = runner, threading.Lock(), {}
        self.threads: dict[str, threading.Thread] = {}

    def get(self, engine: str) -> dict:
        if engine not in ENGINES:
            return {'ok': False, 'out': f'no such engine: {engine} ({", ".join(ENGINES)})'}
        with self.lock:
            s = self.state.get(engine) or {'running': False, 'done': False, 'error': '', 'lines': []}
            return {'ok': True, 'engine': engine, **s, 'lines': list(s['lines'])}

    def start(self, engine: str) -> dict:
        """Starts the install unless one of this engine runs already; {'ok', 'started', ...state}."""
        if engine not in ENGINES:
            return {'ok': False, 'out': f'no such engine: {engine} ({", ".join(ENGINES)})'}
        with self.lock:
            if (self.state.get(engine) or {}).get('running'):
                return {**self.get_locked(engine), 'started': False}
            self.state[engine] = {'running': True, 'done': False, 'error': '', 'lines': []}
        t = threading.Thread(target=self._go, args=(engine,), name=f'install-{engine}', daemon=True)
        self.threads[engine] = t
        t.start()
        return {**self.get(engine), 'started': True}

    def get_locked(self, engine: str) -> dict:
        s = self.state[engine]
        return {'ok': True, 'engine': engine, **s, 'lines': list(s['lines'])}

    def _go(self, engine: str) -> None:
        def out(line) -> None:
            with self.lock:
                ls = self.state[engine]['lines']
                ls.append(str(line))
                del ls[:-LINES_MAX]
        err = ''
        try:
            self.runner(engine, out)
        except sp.CalledProcessError as e:
            err = f'the install failed (exit {e.returncode})'
        except Exception as e:  # noqa: BLE001: whatever it was, the page says it
            err = str(e) or type(e).__name__
        with self.lock:
            self.state[engine].update(running=False, done=not err, error=err)
