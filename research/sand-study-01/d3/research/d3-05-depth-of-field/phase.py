"""Evaluate subpixel edge placement on the actual Study 01 cache grid."""
import json
from pathlib import Path
import sys

import numpy as np

from chart import FOCUS, FAR, linear_output, read_float
from gpu import Lens
from trials import lens_key

X = 1515+77*np.arange(-16,17)
MODES = ("off","original","prototype","disc-64","bilateral","layers-64","closest-64","mixed-64",
         "silhouette-52","masked-52", "masked-64", "filtered-52",
        "bounded-52", "bounded-64", "bounded_filter-52",
        "combined-52", "combined-64", "combined_filter-52")


def test():
    h,w = 1704,3031
    raw = np.zeros((h,w,4),np.uint8)
    z = np.full(w,FAR)
    for x in X:
        raw[:,x-38:x,:3] = 255
        z[x-38:x] = FOCUS
    factor = np.sqrt(.84)+.4*(.5-(np.arange(h)+.5)/h)*940.5/5400
    raw[:,:,3] = np.rint((z[None,:]*factor[:,None]-3500)*255/3200).clip(0,255)
    lens = Lens(raw)
    linear_output(lens)
    info = {}
    splits = np.rint(X*2048/w).astype(int)
    for key in MODES:
        mode,n = lens_key(key)
        lens.use(mode,.352,32,n,diagnostic=True)
        lens.draw()
        frame = read_float()
        patches = np.stack([frame[60:180,x-6:x+6] for x in splits])
        if key=="off":
            pin = patches
        error = abs(patches-pin).mean(axis=(1,2))
        info[key] = dict(mean=float(error.mean()),worst=float(error.max()),
                         errors=error.tolist(),loss=(1-patches[:,:,:6].mean(axis=(1,2))).tolist(),
                         leak=patches[:,:,6:].mean(axis=(1,2)).tolist())
    return dict(cache_x=X.tolist(),screen_x=splits.tolist(),methods=info)


if __name__=="__main__":
    output = Path(sys.argv[1])/"phase.json"
    output.write_text(json.dumps(test(),indent=2,allow_nan=False)+"\n")
