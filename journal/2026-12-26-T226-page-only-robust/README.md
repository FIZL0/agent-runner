# T226: make tests/test_page_only.py robust

- No failure output of T209's gate run was kept (flakes.jsonl has only the name; no gate file shows a FAIL in this suite).
- Tried to reproduce: 8 copies in parallel, then 6 copies beside 40 busy CPU loops: all passed.
- Race found by reading: `free_port()` took a port from `bind(0)`, i.e. from the kernel's ephemeral range, released it,
  and the page-only process / run bind it later (and again after each hand-over). Under a busy gate, other processes'
  outgoing connections and `bind(0)` take ports from that same range, so the port could be gone. Now it picks a free
  port in 20000-32000, below the ephemeral range (32768+), where nothing is handed out automatically.

**Not verified**: that this was the failure in T209's gate (its output was not kept, and load did not reproduce it).
