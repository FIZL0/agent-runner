# T207: live check of B1223 (oversized-image 400)

Tried to make a live session hit a real `image_dimensions_too_large` 400:
- an 8200x20 PNG read by `claude -p` with the Read tool: the session answered ("gray"), no 400.
- the same PNG sent base64 straight in a `--input-format stream-json` user message: answered too, no 400.

The Claude Code CLI on this machine downsizes images before sending, so the refusal cannot be provoked
from here; there is no raw API key (no ANTHROPIC_API_KEY) to send the image past the CLI.
The handling itself is covered offline by tests/test_no_commits.py with the real error text.

**Not verified**: a live session hitting a real oversized-image 400: the CLI resizes images, so none can be made here.
