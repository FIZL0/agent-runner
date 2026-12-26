# F861 container flags

- The shim now reads `run`/`create` options only up to the image name (`_opts_end`: options that take no value are listed; any other takes the next word unless written with `=`), so `img stress --memory 9g` still gets the slot's limits.
- The list of containers Pause paused is kept in the notes folder (`containers-paused.json`), loaded by pause/resume/stop, so Go on after a run restart still unpauses them.
- Real docker check (F860's skipped one): `docker run -d busybox` through the shim showed Memory=MemorySwap=512MiB, NanoCpus and both labels in `docker inspect`.

**Not verified**: podman by hand (same code path); a real run restart while paused (covered by the test clearing the in-memory list).
