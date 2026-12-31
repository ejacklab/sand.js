"""D3 display metrics and the raw (before focus) saturation diagnostic."""
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import json

import numpy as np
from PIL import Image

from capture import metrics, sha
from checks import save, verified
from experiment import ROOT
from replay import HERE

REFERENCE = "87082f648c85a6d7f7cbb000a40d4e177685457ec3d4e0ee841c6cd0bcb74277"


def pixels(data):
    return np.asarray(Image.open(BytesIO(data)).convert("RGB"))


def luma(rgb):
    return rgb @ np.array([.2126, .7152, .0722])


def increments(rgb, dark):
    # Use exact decimal weights. 5-gray minus 3-gray must count as exactly 2.
    return (rgb.astype(np.int32) - dark) @ np.array([2126, 7152, 722], dtype=np.int32)


def compare(rgb, original, dark):
    y = luma(rgb)
    field = y[250:400, 1300:1600]
    delta = np.abs(rgb.astype(np.int16) - original)
    result = dict(detail=round(float(sum(np.abs(np.diff(field, axis=i)).mean()
                                          for i in (0, 1)) / 2), 5),
                  mae=round(float(delta.mean()), 6),
                  different=int((delta.max(axis=2) > 0).sum()),
                  clipped=int((rgb.max(axis=2) == 255).sum()))
    if dark is not None:
        diff = increments(rgb[230:460, 200:1700], dark[230:460, 200:1700])
        result.update(spread=int((diff >= 20000).sum()), points=int((diff >= 160000).sum()),
                      p999=round(float(np.percentile(diff, 99.9))/10000, 4),
                      peak=float(diff.max())/10000,
                      spot_y=round(float(y[384, 1557]), 4),
                      over64=int((diff >= 640000).sum()))
    return result


def check(obs):
    folder = Path(obs["folder"])
    code = verified(folder/obs["js"], obs["js_sha"])
    subprocess.run(["node", "--check"], input=code, check=True)
    raw = subprocess.check_output([sys.executable, HERE/"replay.py"], input=code)
    metadata, png = raw.split(b"\n", 1)
    result = json.loads(metadata)
    rgb = pixels(png)
    result.update(metrics(png))
    if obs["id"] == "baseline":
        original = pixels(verified(ROOT.parent/"Sand-Study-01.png", REFERENCE))
        if np.abs(rgb.astype(np.int16)-original).mean() > 1:
            raise ValueError("Replay fails published RGB guard")
    else:
        original = pixels(verified(folder/obs["baseline"]["png"], obs["baseline"]["png_sha"]))
    dark = None
    if "off" in obs:
        dark = pixels(verified(folder/obs["off"]["png"], obs["off"]["png_sha"]))
    result.update(compare(rgb, original, dark))
    digest = sha(png)
    name = f'{obs["id"]}-{digest[:16]}.png'
    save(folder/name, png)
    return dict(result, png=name, png_sha=digest)
