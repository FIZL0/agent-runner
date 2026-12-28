# B1245: gate worktrees are trimmed

Obvious code fix: gate_pool.py never called slots.trim (grep shows no trim call there on main), so slot_max_gb
never held for gates/gate1..N.

- GatePool takes `trim` (default slots.trim when it has a repo). Each gate trims its own worktree before prepare
  (it is claimed then, so nothing runs in it); once per pool, gates numbered above its size are cleaned whole.
- `clean_idle(why)` claims idle gates (entry CLEANING) while cleaning; `clean_gates(root, why)` covers live pools'
  idle gates and any gate dir no pool owns. loop.low_disk calls it for SLOTS_DIR/gates.

Before (main's gate_pool with the new test): `TypeError: GatePool.__init__() got an unexpected keyword argument 'trim'`
— no way to trim at all. After: tests/test_gate_pool.py t_gate_trim passes (over-cap idle gate trimmed, running gate
left alone, gate4/gate5 cleaned).

**Not verified**: a real run's 150 GB Cargo gate being shrunk (no such gate here); the trim itself is slots.trim,
already tested for slots.
