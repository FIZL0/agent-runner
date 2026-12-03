# R27 Goal G1: Windows

Windows support is already wide (ConPTY, plat.py, VM test tool). Gaps found: unguarded fcntl in usage fetch, pty in Tools terminal, no POSIX-scan test, no Windows doc section, no VM gate run recorded (no VM on this machine). Queued: B975, B976, T40, T41, D16, R28.
