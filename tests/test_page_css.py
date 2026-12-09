"""Page CSS checks. B1048: a pinned chat row's padding clears its pin button on a pointer."""
import re, sys
from pathlib import Path

css = (Path(__file__).resolve().parent.parent / "agent_runner/page/020-chats.css").read_text()
fails = 0

def check(ok, msg):
    global fails
    print(("ok   " if ok else "FAIL ") + msg)
    fails += 0 if ok else 1

pin = re.search(r"\.crow \.pin\{[^}]*?right:(\d+)px[^}]*?width:(\d+)px", css)
check(pin is not None, "pin button has right and width")
hover = css[css.index("@media (hover:hover)"):]
pad = re.search(r"\.crow:has\(\.pin\.on\) \.thread\{padding-right:(\d+)px", hover)
check(pad is not None, "hover block pads a pinned row")
if pin and pad:
    edge = int(pin.group(1)) + int(pin.group(2))
    check(int(pad.group(1)) >= edge + 4, f"pinned row padding {pad.group(1)}px clears pin edge {edge}px")
sys.exit(1 if fails else 0)
