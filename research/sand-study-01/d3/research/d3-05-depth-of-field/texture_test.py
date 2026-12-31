"""A focused vertical edge should leave the background defocused right up to the edge."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.special import j1

from chart import FOCUS, FAR, P, W, H, alpha, linear_output, read_float
from gpu import Lens
from trials import lens_key


def target():
    raw = np.ones((H,W,4),np.uint8)*255
    phase = np.cos(2*np.pi*np.arange(H)/6)
    raw[:,:W//2,3] = alpha(FOCUS)
    raw[:,W//2:,3] = alpha(FAR)
    raw[:,W//2:,:3] = np.rint(255*np.sqrt(.5+.4*phase[:,None,None]))
    radius = 32*P*(1/FOCUS-1/FAR)
    v = 2*np.pi*radius/6
    return raw, .5+.4*phase*2*j1(v)/v


def measure(output,ideal,first=1024):
    result = {}
    for x,label in ((first,"adjacent"),(1084,"interior")):
        a = output[90:270,x:x+6]
        d = a-ideal[90:270,None]
        result[label] = dict(mae=float(abs(d).mean()),bias=float(d.mean()),
                             contrast=float(a.std()),first_column=float(abs(d[:,0]).mean()))
    return result


def run(out):
    raw,ideal = target()
    results = dict(ideal_mean=.5,ideal_sd=float(ideal.std()))
    captures = []
    for key,depth,first in (("methods",FOCUS,1024),("partial",5400.,1027)):
        # At depth 5400 the foreground disc reaches only 2.315 pixels.
        # Start at 3.5 pixels to isolate the uncovered far surface.
        raw[:,:W//2,3] = alpha(depth)
        lens = Lens(raw)
        linear_output(lens)
        methods = {}
        images = []
        for name in ("off","original","prototype","disc-64","bilateral","layers-64","closest-64",
                     "mixed-64","silhouette-52","masked-52","masked-64","filtered-52",
                     "bounded-52","bounded-64","bounded_filter-52",
                     "combined-52","combined-64","combined_filter-52"):
            mode,taps = lens_key(name)
            lens.use(mode,.352,32,taps,diagnostic=True)
            lens.draw()
            data = read_float()
            methods[name] = measure(data,ideal,first)
            images.append(data[90:126,992:1064].copy())
        captures.append(images)
        results[key] = methods
    np.save(out/"stripes.npy",np.asarray(captures))
    (out/"texture.json").write_text(json.dumps(results,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    run(Path(sys.argv[1]))
