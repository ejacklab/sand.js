"""Each invocation covers a named wave of paired frames."""
import sys
from pathlib import Path
from srr import run_group, prepare_review
import job
from render import HERE, replay, source_for
from checks import verified
from capture import sha

out = Path(sys.argv[1])
inputs = [HERE/'render.py', HERE/'transport.js', HERE/'dense.js', replay.HERE/'scene.cjs', replay.HERE/'replay.py']
records = {}
for name in sys.argv[3:]:
    mode, _, effect = name.partition('-')
    path = out/name
    obs = dict(name=name,path=str(path),js=sha(source_for(effect).encode()),
               tools=[sha(p.read_bytes()) for p in inputs])
    records.update(run_group(out,{name:(job,obs)},max_workers=1))
    for file,digest in records[name].result.items():
        verified(path/file,digest)
    print(name,records[name].reused,flush=True)
print(prepare_review(out,sys.argv[2],records,required=set(sys.argv[3:]),
                     instructions='Compare matched PNGs and stats against D3-07 PROTOCOL.md.'))
