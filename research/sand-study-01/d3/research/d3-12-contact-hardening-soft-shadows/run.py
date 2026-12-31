"""Serialize the GPU work and bind reporting to exact, independently selected checks."""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys

import numpy as np
import PIL
from srr import run_group,prepare_review
from srr.checkpoints import digest, read_record

import study12
from study12 import D3,PBR,HERE
from checks import verified,save
from capture import sha
import render12
from replay import ANGLE


def runtime():
    files = [HERE/'render12.py',PBR/'scene.cjs',PBR/'replay.py',D3/'checks.py',D3/'capture.py',
             D3.parent/'Sand-Study-01.png',*(ANGLE/p for p in ('libEGL.so','libGLESv2.so','libvk_swiftshader.so','libvulkan.so.1'))]
    return dict(node=subprocess.check_output(['node','-v'],text=True).strip(),python=sys.version,
                numpy=np.__version__,pillow=PIL.__version__,system=platform.platform(),
                files={p.name:sha(p.read_bytes()) for p in files})


def inputs(root,name,env):
    js = study12.source(name)
    src,page = study12.study()
    changed = page.replace(src,js).encode()
    return dict(name=name,path=str(root/name),environment=env,js=sha(js.encode()),
                observed=sha(study12.observe(js).encode()),page=sha(changed),base=sha(src.encode()))


def verify(root,name,module,obs,files):
    candidates = list(root.glob(name+'-????????????????.json'))
    if len(candidates)!=1:
        raise ValueError(f'Expected exactly one checkpoint for {name}')
    path = candidates[0]
    rec = read_record(path)
    expect = dict(check=name,observations=obs,source_sha256=sha(Path(module.__file__).read_bytes()))
    if rec['inputs']!=expect or path.name!=f'{name}-{digest(expect)[:16]}.json' or set(rec['result'])!=set(files):
        raise ValueError('Mixed inputs or invalid manifest '+name)
    return {k:verified(root/name/k,v) for k,v in rec['result'].items()}


def frame(root,name,env):
    files = ['preview.html','sharp.png','focus.png','visibility.f32','sun.png','run.json']
    if name=='original':
        files.append('top.f32')
    return verify(root,name,render12,inputs(root,name,env),files)


def execute(root,names):
    if len(set(names))!=len(names) or 'original' not in names:
        raise ValueError('Select distinct experiments including original')
    env = runtime()
    jobs = {}
    for name in names:
        obs = inputs(root,name,env)
        if list(root.glob(name+'-????????????????.json')):
            frame(root,name,env)
        jobs[name] = (render12,obs)
    # GL contexts are thread-local. One SRR pool owns all the draws of this wave.
    render12.engine = None
    items = run_group(root,jobs,max_workers=1)
    for name,item in items.items():
        frame(root,name,env)
        print(name,'reuse' if item.reused else 'pass',flush=True)
    links = '\n'.join(f'* [{n}]({n}/focus.png) · [Sharp]({n}/sharp.png) · [Sun]({n}/sun.png)' for n in names)
    print(prepare_review(root,'penumbra',items,required=set(names),
          instructions='Review both edges, contacts and the focused and blurred texture. Give separate physical and visual verdicts.\n'+links))


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('names',nargs='+')
    args = cli.parse_args()
    execute(args.root.resolve(),args.names)
