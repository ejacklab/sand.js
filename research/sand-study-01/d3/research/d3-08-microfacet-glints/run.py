"""Submit an explicit set of independent glint checks to the private SRR installation."""
import json
import platform
from pathlib import Path
import subprocess
import sys
import numpy as np
import PIL
from models import D3, HERE, PBR, source, CONTROLS, MAIN
from decisions import parse
from checks import save, verified
from capture import sha
from experiment import HTML, JS
import frame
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
    return frame,dict(folder=str(folder),name=name,script=path.name,sha=digest,environment=env)


def run(folder,wave,names):
    plan = parse((HERE/"plan.json").read_text())
    if [(x["id"],x["amount"]) for x in plan["run"]] != [("D3-08",1.)]:
        raise ValueError("Only the full D3-08 probe is selected")
    folder.mkdir(parents=True,exist_ok=True)
    env = environment()
    jobs = {n:job(folder,n,source(n),env) for n in names}
    for _,obs in jobs.values():
        subprocess.run(["node","--check",folder/obs["script"]],check=True)
    rows = run_group(folder,jobs,max_workers=1)
    summary = {}
    prompt = [plan["goal"],"Check an outside area, challenge suppression and recalculate a metric."]
    for n,row in rows.items():
        obs = jobs[n][1]
        verified(folder/obs["script"],obs["sha"])
        for path,digest in row.result["files"].items():
            verified(folder/path,digest)
            prompt.append(f"[{n}]({path})")
        for key in ("alpha","scene","driver"):
            if row.result[key]!=rows["original"].result[key]:
                raise ValueError("Mixed "+key)
        summary[n] = dict(script_sha=obs["sha"],**row.result)
        print(n,"reuse" if row.reused else "render",row.result["seconds"],flush=True)
    packet = prepare_review(folder,wave,rows,required=set(names),instructions="\n".join(prompt))
    save(folder/(wave+".json"),(json.dumps(dict(environment=env,packet=packet.name,
                                               frames=summary),indent=2)+"\n").encode())
    print(packet)


if __name__ == "__main__":
    wave = sys.argv[1]
    run(Path(sys.argv[2]),wave,{"controls":CONTROLS,"models":MAIN,"refine":MAIN+("limited",)}[wave])
