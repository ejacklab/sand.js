"""Serial, restartable DOF research. Run inside the D3-05 folder."""
import argparse
import json
from pathlib import Path
import platform
import subprocess

import numpy as np
import PIL
import scipy
from srr import run_group, prepare_review

import build
from build import HERE, NATIVE, D3
import trials
from trials import KEYS, REFERENCES, digest, tag


def environment():
    from terrain import gl, egl, init_gl
    display,context = init_gl()
    gpu = [gl.glGetString(key).decode() for key in (0x1F01,0x1F02)]
    egl.eglMakeCurrent(display,None,None,None)
    egl.eglDestroyContext(display,context)
    egl.eglTerminate(display)
    return dict(python=platform.python_version(),system=platform.platform(),
                node=subprocess.check_output(["node","-v"],text=True).strip(),
                pillow=PIL.__version__,numpy=np.__version__,scipy=scipy.__version__,gpu=gpu)


def run(state,cache,refs):
    build.study()
    ref_files = [HERE/"aperture.py",NATIVE/"terrain.py",D3.parent/"study.js",
                 D3/"modules/d3_03_planar_reflection.py",D3/"modules/common.py"]
    ref_hashes = {p.name:digest(p) for p in ref_files}
    code = [D3/"modules/d3_05_dof.py",D3.parent/"Sand-Study-01.html",
            D3.parent/"Sand-Study-01.png",D3/"experiment.py",D3/"checks.py",NATIVE/"resolve.py",
            *[HERE/file for file in ("build.py","lens.glsl","silhouette.glsl","decode.glsl","pyramid.js",
                                     "gpu.py","trials.py","chart.py")]]
    common = dict(runtime=environment(),reference_sources=ref_hashes,
                  code={p.name:digest(p) for p in code})
    evidence = {}
    def submit(name,job,folder,**extra):
        obs = dict(common,job=job,folder=str(folder),**extra)
        for record in state.glob(name+"-*.json"):
            if len(record.stem)==len(name)+17:
                old = json.loads(record.read_text())["inputs"]
                if old["observations"]!=obs or old["source_sha256"]!=digest(HERE/"trials.py"):
                    raise ValueError("Changed inputs. Keep this trial and choose fresh state.")
        item = run_group(state,{name:(trials,obs)},max_workers=1)[name]
        for file,expected in item.result.items():
            if digest(folder/file)!=expected:
                raise ValueError(f"Changed artifact {name}/{file}")
        print(name,"REUSE" if item.reused else "PASS",flush=True)
        evidence[name]=item

    submit("cache","cache",cache)
    for name in KEYS:
        submit(name,"frame",state/name,mode=name,cache=str(cache),baseline=evidence["cache"].checksum)
    submit("chart","chart",state/"charts")
    for case in REFERENCES:
        key = tag(*case)
        submit("ref-"+key,"reference",refs/key,case=list(case))
    required = {"cache","chart",*KEYS,*["ref-"+tag(*case) for case in REFERENCES]}
    links = " · ".join(f"[{name}]({name}/352-32.png)" for name in KEYS)
    print(prepare_review(state,"lenses",evidence,required=required,
          instructions="See PROTOCOL.md. Check near spread, focused grain detail and a distant control. "
                       "Recompute a boundary comparison. State limitations.\n\n"+links),flush=True)
    return evidence


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out",type=Path)
    cli.add_argument("--cache",type=Path)
    cli.add_argument("--refs",type=Path)
    args = cli.parse_args()
    run(args.out.resolve(),(args.cache or args.out/"terrain").resolve(),
        (args.refs or args.out/"pupil").resolve())
