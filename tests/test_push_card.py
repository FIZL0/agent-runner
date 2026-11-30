"""F524a: the one-time 'Turn on notifications?' card in the page JS."""
from pathlib import Path

JS = (Path(__file__).resolve().parent.parent / "agent_runner/page/125-push.js").read_text()

assert "function pushCard" in JS
assert "(display-mode: standalone)" in JS, "standalone check"
assert "getSubscription()" in JS.split("function pushCard")[1], "no-subscription check"
assert "localStorage.setItem(PUSH_ASKED" in JS and "localStorage.getItem(PUSH_ASKED)" in JS, "Not now remembered"
assert "Not now" in JS and "data-pushcard-on" in JS
card = JS.split("function pushCard")[1]
assert card.index("data-pushcard-on") < card.index("pushOn()"), "permission asked only after the tap"
assert "requestPermission" not in card, "the card never asks before a tap"
assert "background:var(--surface" in card and "border:" in card and "padding:" in card, "a real card"
assert "env(safe-area-inset-bottom)" in card and "paddingBottom" in card, "room kept above the inset"
print("ok")
