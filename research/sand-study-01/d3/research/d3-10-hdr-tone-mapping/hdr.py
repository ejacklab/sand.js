"""Cache key includes the effective scene or operator, sources and input images."""
import os
import platform
from pathlib import Path
import subprocess
import sys

import numpy as np
from srr import run_group,prepare_review
import job
from storage import HERE, source, replay, FORMATS, experiment, d3_10_hdr
from capture import sha


def observation(root,name):
    files=[HERE/'storage.py',replay.HERE/'replay.py',replay.HERE/'scene.cjs']
    args=[]
    outputs=['stats.json']
    if name in ('plain','beck','glints'):
        driver='storage.py'
        modes=list(FORMATS) if name=='plain' else ['byte','linear']
        args=[name,*modes]
        js=source(name)
        effective=[sha(js.encode()),experiment.HTML]
        if name=='plain':
            outputs.append('probe.png')
            effective.append(sha(d3_10_hdr.apply(js,1).encode()))
        outputs += [m+suffix for m in modes for suffix in ('.png','-raw.npy','-lens.npy')]
    else:
        from operators import glsl
        driver='look.py'
        files.extend([HERE/driver,HERE/'operators.py'])
        args=[name]
        effective=[sha(glsl(name).encode()),job.digest(root/'plain/linear-lens.npy'),
                   job.digest(root/'plain/byte.png')]
        outputs+=['fixed.png','matched.png','high.png','low.png']
    return dict(driver=driver,dest=str(root/name),args=args,outputs=outputs,effective=effective,
                sources=[job.digest(p) for p in files],python=platform.python_version(),numpy=np.__version__,
                node=subprocess.check_output(['node','-v'],text=True).strip(),
                threads=os.environ.get('LP_NUM_THREADS'),platform=platform.platform())


def run(root,wave,names):
    records={}
    for name in names:
        obs=observation(root,name)
        records.update(run_group(root,{name:(job,obs)},max_workers=1))
        for key,digest in records[name].result.items():
            if job.digest(root/name/key)!=digest:
                raise ValueError('Saved output changed: '+key)
        print(name,'reused' if records[name].reused else 'rendered',flush=True)
    print(prepare_review(root,wave,records,required=set(names),
                         instructions='Inspect matched native crops and intermediate readings against PROTOCOL.md.'))


if __name__=='__main__':
    run(Path(sys.argv[1]),sys.argv[2],sys.argv[3:])
