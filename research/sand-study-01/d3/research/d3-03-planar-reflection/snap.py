"""Ablation requested by the independent reviewer. Keep tap centers, remove rejection."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

from optics import pool, HEIGHT, WIDTH
from passes import digest
from resolve import frames

REJECT = "if(textureLod(world,vec2(1.-center.x,center.y),0.).y>=level) continue;"


def check(obs):
    state = Path(obs["state"])
    folder = state/"snap"
    folder.mkdir()
    source = Path("water.glsl").read_text()
    if source.count(REJECT)!=1:
        raise ValueError("Water eligibility test changed")
    (folder/"water.glsl").write_text(source.replace(REJECT,""))
    subprocess.run([sys.executable,"-B",Path(__file__).resolve(),state,str(obs["pitch"])],
                   cwd=folder,check=True)
    mask = pool(state,obs["pitch"])[0]
    yy = ((np.arange(1152)+.5)*HEIGHT/1152).astype(int)
    xx = ((np.arange(2048)+.5)*WIDTH/2048).astype(int)
    visible = mask[np.ix_(yy,xx)]
    image = np.array(Image.open(folder/"frame.png"))
    reference = np.array(Image.open(state/"reference/frame.png"))
    delta = abs(image[visible].astype(int)-reference[visible])
    return dict(smooth_mae=float(delta.mean()),max_error=int(delta.max()),
                count=len(delta),frame_sha256=digest(folder/"frame.png"),
                shader_sha256=digest(folder/"water.glsl"))


if __name__=="__main__":
    state = Path(sys.argv[1])
    for _,_,image,_ in frames(state,float(sys.argv[2]),["guarded"]):
        Image.fromarray(image).save("frame.png")
