#!/usr/bin/env python3
# T130: a stand-in for `claude -p` in the demo. F4's first attempt commits a failing test (the merge gate fails);
# once its brief carries the `plan retry` note, it commits the passing code instead. Other tasks: a trivial file.
import os, re, subprocess, sys, time
p = sys.argv[sys.argv.index('-p') + 1] if '-p' in sys.argv else sys.argv[1]
log = '/home/rycs/runs/agent-runner/s1/demo-t130-agent.log'
open(log, 'a').write(f'--- {time.ctime()} cwd={os.getcwd()} argv={sys.argv[1:4]}\n{p[-1500:]}\n')
m = re.search(r'Your task is (\w+)', p)
if not m:
    print('nothing to do'); sys.exit(0)
tid = m[1]
g = lambda *a: subprocess.run(['git', *a], capture_output=True, text=True)
run = '/home/rycs/runs/agent-runner/s1/run'
if tid == 'F4':
    retried = 'retry: last attempt stopped at' in p
    open('daypart.py', 'w').write('def daypart(h):\n    return "Good morning" if h < 12 else "Good afternoon" if h < 18 else "Good evening"\n')
    body = 'self.assertEqual(daypart(9), "Good morning")' if retried else 'self.assertEqual(daypart(9), "BROKEN on purpose")'
    open('test_daypart.py', 'w').write(f'import unittest\nfrom daypart import daypart\nclass T(unittest.TestCase):\n    def test_it(self):\n        {body}\n')
    open(log, 'a').write(f'F4 retried={retried}\n')
else:
    open(f'{tid.lower()}_note.txt', 'w').write('done\n')
g('add', '-A'); g('commit', '-qm', f'{tid} fake work')
r = subprocess.run([run, 'done', tid, f'{tid} fake work', '--changelog', f'Added: {tid}', '--review', 'skipped',
                    '--result', 'fixed', '--did', 'fake'], capture_output=True, text=True)
open(log, 'a').write(f'done {tid}: {r.returncode}\n{r.stdout[-800:]}{r.stderr[-800:]}\n')
print('finished')
