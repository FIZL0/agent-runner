import sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from agent_runner import web as W, state as S, config as CF
S.C = CF.Config(Path(sys.argv[1]))
srv = W.serve('tok337', 0, '127.0.0.1')
print('PORT', srv.server_address[1], flush=True)
time.sleep(900)
