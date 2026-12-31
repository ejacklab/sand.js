"""SRR checker for one independent water mode. No candidate inherits another's buffer."""
import json
import hashlib
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

from passes import digest


def check(obs):
    state = Path(obs["state"])
    mode = obs["mode"]
    path = state/mode
    path.mkdir(exist_ok=True)
    subprocess.run([sys.executable,"-B",__file__,state,str(obs["pitch"]),mode],check=True)
    return {file: digest(path/file) for file in ("frame.png","pool.npy","timing.json")}


if __name__ == "__main__":
    from resolve import frames
    from optics import pool

    state, pitch, mode = Path(sys.argv[1]),float(sys.argv[2]),sys.argv[3]
    mask,_,_,_ = pool(state,pitch)
    original = np.load(state/"eye/color.npy",mmap_mode="r")
    for name,raw,frame,timing in frames(state,pitch,[mode]):
        if not np.any(frame) or frame.shape!=(1152,2048,3):
            raise ValueError("Empty or mis-sized frame")
        if raw is None:
            raw = original
        out = state/name
        # Losslessly retain the changed rectangle for checking the mask and halo.
        y,x = np.where(mask)
        region = np.s_[y.min()-48:y.max()+49,x.min()-48:x.max()+49]
        outside = np.any(raw!=original,axis=-1)
        outside[region] = False
        timing["changed_beyond_roi"] = int(outside.sum())
        timing["outside_hash"] = hashlib.sha256(raw[~mask].tobytes()).hexdigest()
        np.save(out/"pool.npy",raw[region])
        Image.fromarray(frame).save(out/"frame.png",compress_level=1)
        (out/"timing.json").write_text(json.dumps(timing,indent=2)+"\n")
