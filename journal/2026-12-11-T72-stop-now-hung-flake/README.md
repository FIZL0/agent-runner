# T72: test_stop_now hung case robust to load

The check "ended, and said so" had two races: the output ends with "run stopped: T2 stays queued..." when STATE already lists T2 on its slot (B1070 cut line), and the hung path waits BEGIN (5s) plus TERM per signal before ending the run, so 25s was tight under load. Now the last line must start with "run stopped" and the bound adds BEGIN + 2*TERM.

Suite passes alone.

**Not verified**: the original failure under load could not be reproduced on demand; which of the two races hit is a guess (both fixed).
