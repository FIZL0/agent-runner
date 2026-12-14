"""F748: shots of the lab run page with one chat holding unsent text (python3 journal/.../shot_unsent.py OUTDIR)."""
import base64, json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
from agent_runner import shot  # noqa: E402
import lab  # noqa: E402

out = Path(sys.argv[1])
srv, _ = lab.serve(port=0)
url = f'http://127.0.0.1:{srv.server_address[1]}/?t={lab.TOKEN}'
try:
    for width in (390, 1280):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            prof = os.path.join(tmp, 'p')
            proc = subprocess.Popen([shot.browser(), *shot.flags(width, 900, True), f'--user-data-dir={prof}',
                                     '--remote-debugging-port=0', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                port = shot.devtools_port(prof, proc)
                with urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=10) as r:
                    page = [t for t in json.load(r) if t.get('type') == 'page'][0]
                tab = shot.Tab(page['webSocketDebuggerUrl'])
                tab.call('Emulation.setDeviceMetricsOverride', width=width, height=900, deviceScaleFactor=1, mobile=False)
                tab.call('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': 'dark'}])
                tab.call('Page.navigate', url=url)
                time.sleep(4)
                name = tab.eval("(document.querySelector('[data-crow]')||{dataset:{}}).dataset.crow||''")
                print('chat:', name)
                tab.eval(f"localStorage.setItem('ar-draft:'+(typeof CHATS_OF==='string'?CHATS_OF:'')+{json.dumps(name)},'half a thought')")
                tab.eval("render(true)")
                if width < 800:
                    tab.eval("S.drawer=true;render(true)")
                time.sleep(1.5)
                print('labels:', tab.eval("document.querySelectorAll('.dsub.unsent').length"))
                print('overflow:', tab.eval(shot.OVERFLOW_JS))
                png = tab.call('Page.captureScreenshot', format='png').get('data', '')
                (out / f'unsent-{width}.png').write_bytes(base64.b64decode(png))
                tab.close()
            finally:
                proc.kill(); proc.wait(timeout=10)
finally:
    srv.stop()
