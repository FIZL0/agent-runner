"""F651: a concept's full page has a Download icon left of its X that saves the options page as a .html file."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / 'agent_runner' / 'page'


def main() -> None:
    js_src = (PAGE / '140-plan.js').read_text(encoding='utf-8')
    fn = 'function conceptFrame(' + js_src.split('function conceptFrame(', 1)[1].split('\n/*', 1)[0]
    js = ("const S={frameFull:{}},I={ext:'',x:'X'},esc=s=>String(s).replace(/\"/g,'&quot;'),tq=p=>p+'?t=k';" + fn +
          ";const n={id:'K12',title:'Pick a \"theme\"!',frame:'concept/K12'};const a=conceptFrame(n);"
          "S.framePage='K12';console.log(JSON.stringify([a,conceptFrame(n)]))")
    r = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-500:]
    card, full = json.loads(r.stdout)
    assert 'cfdl' not in card, card
    assert 'class="icon cfdl" href="concept/K12?t=k" download="K12-pick-a-theme.html"' in full, full
    assert full.index('cfdl') < full.index('cfclose'), 'download sits before the X'
    css = (PAGE / '070-plan.css').read_text(encoding='utf-8')
    assert '.cfpage .cfdl{position:absolute' in css
    print('ok')


if __name__ == '__main__':
    main()
    sys.exit(0)
