"""SRR measurements kept separate from the frame-producing jobs."""
from pathlib import Path
import subprocess
import sys

from trials import digest


def check(obs):
    task = obs["task"]
    out = Path(obs["folder"])
    cache = Path(obs["cache"])
    args = {
        "phase": [out],
        "texture_test": [out],
        "score": [out,cache,obs["refs"]],
        "picking": [out,cache],
        "closeup": [out/"closeup",cache],
        "scale": [cache,out/"scale"],
        "interaction": [out,cache],
    }
    subprocess.run([sys.executable,"-B",task+".py",*args[task]],check=True)
    files = {"texture_test":["texture.json","stripes.npy"],"phase":["phase.json"], "score":["results.json"], "interaction":["interaction.json"],"picking":["picking.json"],
             "closeup":["closeup/"+k for k in ("closeup.json","pinhole.png","disc.png","reference.png")],
             "scale":["scale/scale.json",*["scale/"+a+"-"+b+".png"
                      for a in ("macro","near","landscape","clear","haze") for b in ("off","disc")]]}
    return {path:digest(out/path) for path in files[task]}
