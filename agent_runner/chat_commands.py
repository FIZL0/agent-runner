"""F539: the slash commands a control session on the harness loop takes (copilot, codex, gemini, ollama: any
`[models] control` of another provider's), for the run app's composer menu and for the session itself.

The harness loop has no slash commands of its own, so these are told to it in its brief (`brief`): the runner's own
(/run /since /new /pause /slots /stop …, as guide.control_skills writes them for Claude Code), /model, which sets
`[models] control`, and the skills and commands under the project's and the person's `.claude`. A Claude Code one
(/clear, /compact, /follow …) it answers plainly as not available here."""

from __future__ import annotations

import re
from pathlib import Path

# the runner's own commands, in the menu's order (/new is /control's other name on the harness loop: no /clear there)
OWN_ORDER = ('run', 'since', 'new', 'control', 'pause', 'stop', 'slots', 'model')
# Claude Code's, or a runner one that needs a Claude Code tool: the session says so instead
CLAUDE_ONLY = {'follow': 'it needs Claude Code\'s live watch tool'}
MODEL_DESC = 'Set the model new chats run on ([models] control)'


def _desc(text: str) -> str:
    """The `description:` of a SKILL.md's front matter, '' for none (as web_commands.skill_description, which runs
    in web's namespace and cannot be imported)."""
    m = re.match(r'---\s*\n(.*?)\n---', text, re.S)
    d = re.search(r'^description:\s*(.+)$', m.group(1), re.M) if m else None
    return d.group(1).strip().strip('"\'') if d else ''


def skill_files(base: Path) -> list[tuple[str, Path]]:
    """[(name, file)] under a `.claude` folder: skills/<name>/SKILL.md and commands/<name>.md."""
    out = [(f.parent.name, f) for f in sorted(base.glob('skills/*/SKILL.md'))]
    return out + [(f.stem, f) for f in sorted(base.glob('commands/*.md'))]


def own(cmd: str) -> dict[str, tuple[str, str]]:
    """{name: (its line for the menu, what the session does)} of the runner's own commands on the harness loop."""
    from agent_runner.control import CONTROL_SKILL
    from agent_runner.guide import control_skills
    out: dict[str, tuple[str, str]] = {}
    for name, text in control_skills(cmd, CONTROL_SKILL).items():
        if name in CLAUDE_ONLY:
            continue
        desc = re.sub(r'\s*\(the person typed /\S+?(, or [^)]*)?\)\.?$', '', _desc(text))
        body = text.split('---', 2)[-1].strip()
        if 'hand it over as a page:' in body:  # the Claude Code way to publish one: here, the publish_page tool
            body = body.split('hand it over as a page:')[0] + ('hand it over as a page: a plain HTML file (a `<pre>` '
                                                                'of the text) through publish_page, and reply with its '
                                                                'link and a one-line gist.')
        out[name] = (desc, body)
    if CONTROL_SKILL in out:  # its Claude Code body waits for a claude.ai link, which a chat here never has
        out[CONTROL_SKILL] = out['new'] = (out[CONTROL_SKILL][0], f'Run `{cmd} control --new` and say in one line '
                                           'what it printed.')
    out['model'] = (MODEL_DESC,
                    'With a model name (e.g. `opus`, `copilot:gpt-5`, `codex:gpt-6-sol`): set `control = "<name>"` '
                    'in the [models] table of runner.local.toml at the main checkout\'s root (git-ignored: edit it in '
                    'place; add the table when it is not there), and say in one line that new chats run on it, this '
                    f'one stays on its model. Bare: say what [models] control is now (`{cmd} settings`).')
    return out


def project_skills(root: Path) -> dict[str, tuple[str, Path]]:
    """{name: (its line, its file)} of the skills and commands under the project's and the person's `.claude`."""
    out: dict[str, tuple[str, Path]] = {}
    for base in (Path(root) / '.claude', Path.home() / '.claude'):
        for name, f in skill_files(base):
            if name not in out:
                try:
                    out[name] = (_desc(f.read_text(encoding='utf-8', errors='replace'))[:120], f)
                except OSError:
                    continue
    return out


def menu(cmd: str, root: Path) -> list[dict]:
    """The composer menu of a chat on the harness loop: [{'name', 'desc'}], the runner's own first, then the skills."""
    o = own(cmd)
    seen = {n: o[n][0] for n in sorted(o, key=lambda n: (OWN_ORDER.index(n) if n in OWN_ORDER else len(OWN_ORDER), n))}
    for name, (desc, _) in project_skills(root).items():
        seen.setdefault(name, desc)
    return [{'name': n, 'desc': d} for n, d in seen.items()]


def brief(cmd: str, root: Path) -> str:
    """The part of a harness loop control session's brief that makes it take slash commands."""
    lines = ['', '## Slash commands',
             'A message that starts with `/name` is a slash command; the words after it are its $ARGUMENTS. Do what '
             'its line below says:']
    for name, (_, body) in own(cmd).items():
        lines.append(f'- /{name}: {" ".join(body.split())}')
    for name, (_, f) in project_skills(root).items():
        lines.append(f'- /{name}: read `{f}` and follow it')
    for name, why in CLAUDE_ONLY.items():
        lines.append(f'- /{name}: not available on this provider: {why}. Say so in one line.')
    lines.append('- Any other `/name`: when it is one of Claude Code\'s own (/clear, /compact, /context, /cost …), say '
                 'plainly, in one line, that /name is a Claude Code command and is not available on this provider; '
                 'else say there is no /name here. Do nothing else.')
    return '\n'.join(lines) + '\n'


def start_goal(line: str, runner_dir: Path) -> dict | None:
    """F606c: a chat line `/goal <text>`, in any chat, starts that goal (goal.new_goal) and returns it; None when the
    line is no /goal command or has no text."""
    from agent_runner import goal
    text = goal.chat_command(line)
    return goal.new_goal(runner_dir, text) if text else None
