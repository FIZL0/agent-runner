# T159: check B1175 during a usage-limit pause

A real usage-limit pause cannot be caused on demand here. The simulated path (pause, paused label on the page, repair wait) is already covered in tests/test_gate_pool.py; added t_limits_marks, which checks limits_paused against real-format `.suspended` marks (future, past, broken).

**Not verified**
- The live run page during a real usage-limit pause: no way to make a real limit hit on demand.
