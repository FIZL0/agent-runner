# R239
Slow merges, median 30 min, worst 13h45, 16 gates at once. Same cause as R208/R223/R228: memory-pressure gate kills, batch blame, serial gate behind deep queue; fix B1358. No new output read. Nothing filed.

**Not verified**: run.log not re-read; relied on earlier notes.
