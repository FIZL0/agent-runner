# F871b merge health: no gates_max raise on a short machine

findings() takes machine_budget.held() records; short (15+ min held, guard kill, or swap) advises one slot fewer instead of gates_max = 3. check() feeds this machine's records to its own runs; remote hosts get none (their held log is not fetched).

**Not verified**: remote hosts are never judged short (held.jsonl is not gathered over ssh); live run not watched.
