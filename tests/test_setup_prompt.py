"""F533: the setup session's first message prepares task worktrees."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_runner import setup  # noqa: E402


def test_prompt_names_worktree_keys():
    for existing in (False, True):
        text = setup.prompt(Path('/tmp/x'), 'pytest', existing)
        for key in ('links', 'copies', 'before_start', 'build', 'slot_env', '.env'):
            assert f'{key}' in text, key
        assert 'fresh worktree' in text
        assert 'git worktree add' in text
        assert 'run the gate there' in text
        assert 'Ask the person only' in text


if __name__ == '__main__':
    test_prompt_names_worktree_keys()
    print('ok')
