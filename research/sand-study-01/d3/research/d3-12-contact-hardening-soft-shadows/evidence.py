"""Join verified SRR checkpoints for one fixed study cohort."""
import json
from pathlib import Path
import subprocess
import sys

import run
import numeric
from study12 import HERE
from capture import sha
from srr import run_group,prepare_review

NAMES = 'original probe zero half fine hard pcss center disk5 adaptive'.split()


def observations(root):
    env = run.runtime()
    frames = {}
    for name in NAMES:
        files = run.frame(root,name,env)
        frames[name] = {k:sha(v) for k,v in files.items()}
        meta = json.loads(files['run.json'])
        common = [meta[k] for k in ['top','mineral_ao','depth','scene','driver']]
        if name=='original':
            control = common
        if common!=control or meta['js']!=run.inputs(root,name,env)['js']:
            raise ValueError('Inconsistent geometry, lighting or code')
    return dict(root=str(root),frames=frames,env=env,compiler=subprocess.check_output(['g++','--version'],text=True),
                helpers={n:sha((HERE/n).read_bytes()) for n in
                         ['test_disk.py','disk.cpp','walls.py','methods.py','study12.py','run.py','PROTOCOL.md']})


def read(root):
    obs = observations(root)
    return obs,run.verify(root,'numeric',numeric,obs,['metrics.json','samples.npy','walls.json'])


if __name__=='__main__':
    root = Path(sys.argv[1]).resolve()
    obs = observations(root)
    if list(root.glob('numeric-*.json')):
        read(root)
    jobs = run_group(root,{'numeric':(numeric,obs)},max_workers=1)
    read(root)
    print('reuse',jobs['numeric'].reused)
    print(prepare_review(root,'geometry',jobs,required={'numeric'},
                         instructions='Check partial visibility, biased contacts, width and convergence in numeric/.'))
