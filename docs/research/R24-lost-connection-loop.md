# R24: why the run page repeats "Lost the run page's connection" after a new chat's first send

Read from the code; not reproduced on the phone.

- The /act replay is not the cause. `ActsOnce` keeps each cid's result in `acts-once.jsonl`, so a send replayed
  after a restart is answered with `again`, not run twice, and the outbox clears (B898 added the transcript match).
- The server is threaded (`ThreadingHTTPServer`), so a slow /act does not block the event stream by itself.
- Likely cause: `Snapshots.get()` (agent_runner/web_snapshot.py) holds its lock while `make()` builds the snapshot.
  Starting a new chat's session makes that build slow. Every open event stream calls `get()`, so all of them
  block on the lock and write no data and no ping. The page's `redial('quiet')` (180-live.js, every 5 s) sees a
  stream silent past two pings, shows the banner after 8 s and dials again; the new stream blocks on the same
  lock, so the loop repeats until the build ends.
- Fix to queue: in `get()` take the lock without waiting when a snapshot already exists; if another stream is
  building one, return the last snapshot, so pings continue. Test: a snapshot maker that sleeps; a second stream
  still gets a ping within PING while the first build runs.
- A server that is really down also shows the banner by design (it says "trying again").
