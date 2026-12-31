"""Run a selected set of independent pages under SRR. One writer per state."""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys

import numpy as np
import PIL
from srr import run_group, prepare_review
from srr.checkpoints import digest
import build
from build import HERE,D3,NATIVE
from capture import sha


def environment():
    from terrain import init_gl,gl
    init_gl()
    return dict(python=platform.python_version(),node=subprocess.check_output(['node','-v'],text=True).strip(),
                numpy=np.__version__,pillow=PIL.__version__,host=platform.platform(),
                gpu=[gl.glGetString(k).decode() for k in (0x1F01,0x1F02)])


def inputs(name,env):
    js,page = build.study()
    code = build.make(name)
    helpers = [HERE/'draw.py',HERE/'run.py',NATIVE/'terrain.py',NATIVE/'resolve.py',
               D3/'modules/d3_03_planar_reflection.py',D3/'modules/common.py']
    return dict(name=name,environment=env,source=sha(js.encode()),effective=sha(code.encode()),
                page=sha(page.replace(js,code).encode()),helpers={p.name:sha(p.read_bytes()) for p in helpers})


def verify(folder,result):
    for file,expected in result.items():
        if sha((folder/file).read_bytes())!=expected:
            raise ValueError('Artifact mismatch '+str(folder/file))


def check(obs):
    folder = Path(obs['folder'])
    folder.mkdir(parents=True,exist_ok=True)
    name = obs['name']
    js,page = build.study()
    src = build.make(name)
    for file,data,key in [('study.js',src,'effective'),('preview.html',page.replace(js,src),'page')]:
        if sha(data.encode())!=obs[key]:
            raise ValueError('Effective source changed')
        (folder/file).write_text(data)
    subprocess.run(['node','--check',folder/'study.js'],check=True)
    subprocess.run([sys.executable,'-B','draw.py',folder],check=True)
    return {f:sha((folder/f).read_bytes()) for f in
            ('study.js','preview.html','map.png','sharp.png','focus.png','draw.json')}


def execute(root,names):
    env = environment()
    jobs = {}
    for name in names:
        obs = inputs(name,env)
        obs['folder'] = str(root/(name+'-'+digest(obs)[:16]))
        jobs[name] = (sys.modules[__name__],obs)
    evidence = {}
    index = {}
    for name,job in jobs.items():
        item = run_group(root,{name:job},max_workers=1)[name]
        folder = Path(job[1]['folder'])
        verify(folder,item.result)
        index[name] = folder.name
        evidence[name] = item
        print(name,folder.name,'REUSE' if item.reused else 'PASS',flush=True)
    prompt = 'Compare the contact, wall, rim and distant texture at native size. Report regressions and limits.\n\n'
    prompt += '\n'.join(f'- [{n}]({d}/focus.png) · [sharp]({d}/sharp.png) · [visibility]({d}/map.png)' for n,d in index.items())
    print(prepare_review(root,'contacts',evidence,required=set(names),instructions=prompt))
    return index


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('state',type=Path)
    p.add_argument('names',nargs='*',default=build.CONTROLS+build.FIRST)
    p.add_argument('--index',default='index.json')
    args = p.parse_args()
    result = execute(args.state.resolve(),args.names)
    path = args.state/args.index
    if path.exists() and json.loads(path.read_text())!=result:
        raise ValueError('Choose another index for a different wave')
    path.write_text(json.dumps(result,indent=2)+'\n')
