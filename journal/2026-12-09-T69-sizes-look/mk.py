import json, os, re, subprocess, sys, tempfile
from pathlib import Path
from unittest import mock
WT = '/home/rycs/runs/agent-runner/s3'
sys.path[:0] = [WT + '/tests', WT]
from agent_runner import ui_model as U, web as W
from _web import fake_repo
src = Path(WT + '/tests/test_page_settings_sizes.py').read_text()
drv = src.split('DRIVER = r"""')[1].split('"""')[0]
tmp = Path(tempfile.mkdtemp()); os.chdir(tmp)
fake_repo(tmp)
with mock.patch.dict(os.environ, {'XDG_CONFIG_HOME': str(tmp / 'xdg')}):
    snap = U.settings()
(tmp / 's.json').write_text(json.dumps(snap)); (tmp / 'd.js').write_text(drv)
o = json.loads(subprocess.run(['node', 'd.js', str(W.PAGE), 's.json'], capture_output=True, text=True, check=True).stdout)
page = W.PAGE.read_text()
css = ''.join(re.findall(r'<style[^>]*>(.*?)</style>', page, re.S))
row = lambda f: f'<div class="setrow" style="display:flex;justify-content:space-between;align-items:center;padding:10px;border-bottom:1px solid #8884"><span>Model sizes</span>{f}</div>'
Path('/tmp/t69/look.html').write_text(f'<!doctype html><meta name=viewport content="width=device-width"><style>{css}</style><body><main style="padding:12px">{row(o["field"])}{row(o["afterPick"])}</main>')
