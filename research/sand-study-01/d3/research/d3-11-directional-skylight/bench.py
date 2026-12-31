"""Time interleaved complete terrain draws on the shared replay."""
import json
import sys
import time
from pathlib import Path
from sky import source, WAVES, plan
from render import compile_pair, replay, sha
from checks import save

r = replay.Replay()
cases = {}
for wave in sys.argv[2:]:
    for name in WAVES[wave]:
        if name in cases or name=='mask':
            continue
        js = source(name,plan(wave))
        cases[name] = (compile_pair(r,js),dict(shader=sha(js.encode()),wall=[],cpu=[]))
for turn in range(4):
    names = list(cases)
    for name in names[turn:]+names[:turn]:
        pid,row = cases[name]
        begin,cpu = time.perf_counter(),time.process_time()
        r.draw(pid)
        row['wall'].append(time.perf_counter()-begin)
        row['cpu'].append(time.process_time()-cpu)
save(Path(sys.argv[1])/'timings.json',json.dumps(dict(driver=r.driver,scene=r.scene_sha,
     draws={n:v[1] for n,v in cases.items()}),indent=2).encode())
