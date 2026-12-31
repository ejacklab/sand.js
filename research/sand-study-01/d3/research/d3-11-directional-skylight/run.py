import platform
from pathlib import Path
import subprocess
import sys
import numpy as np
import PIL
from sky import D3, HERE, PBR, source, WAVES, plan
from checks import save, verified
from capture import sha
from experiment import HTML, JS
import render
from replay import ANGLE
from srr import run_group, prepare_review


def environment():
    paths = [PBR/"replay.py",PBR/"scene.cjs",D3/"experiment.py",D3/"checks.py",
             D3/"capture.py",HERE/"PROTOCOL.md"]
    return dict(study=JS,html=HTML,original=sha((D3.parent/"Sand-Study-01.png").read_bytes()),
                python=platform.python_version(),platform=platform.platform(),numpy=np.__version__,
                pillow=PIL.__version__,node=subprocess.check_output(["node","-v"],text=True).strip(),
                helpers={str(p.relative_to(D3)):sha(p.read_bytes()) for p in paths},
                libraries={p:sha((ANGLE/p).read_bytes()) for p in
                           ("libEGL.so","libGLESv2.so","libvk_swiftshader.so")})


def job(folder,name,js,env):
    digest = sha(js.encode())
    path = folder/(name+"-"+digest[:16]+".js")
    save(path,js.encode())
    return render,dict(folder=str(folder),name=name,script=path.name,sha=digest,environment=env)


def jobs(folder,wave):
    env = environment()
    amount = plan(wave)
    return {n:job(folder,n,source(n,amount),env) for n in WAVES[wave]}


def run(folder,wave):
    folder.mkdir(parents=True,exist_ok=True)
    tasks = jobs(folder,wave)
    for _,obs in tasks.values():
        subprocess.run(['node','--check',folder/obs['script']],check=True)
    rows = run_group(folder,tasks,max_workers=1)
    for name,row in rows.items():
        print(name,'reuse' if row.reused else 'render',row.result['seconds'],flush=True)
        for path,digest in row.result['files'].items():
            verified(folder/path,digest)
    print(prepare_review(folder,wave,rows,required=set(tasks),
          instructions='Inspect the hollow, field and lip. Check against the matched gain.'))


if __name__=='__main__':
    run(Path(sys.argv[2]).resolve(),sys.argv[1])
