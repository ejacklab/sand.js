"""Read verified SRR captures. Report display metrics in native 8-bit units."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from srr.checkpoints import read_record

from run import SEEDS, FIRST
from checks import verified

CENTER = np.s_[396:756, 664:1384]
RIM = np.s_[245:285, 515:770]
HOLLOW = np.s_[350:400, 515:770]


def rgb(path):
    a = np.array(Image.open(path).convert("RGB"), dtype=np.int16)
    if a.shape != (1152, 2048, 3):
        raise ValueError("Unexpected dimensions")
    return a


def luma(a):
    return a @ np.array([.2126, .7152, .0722])


def mean(a):
    return round(float(a.mean()), 6)


def frame(image, reference):
    y = luma(image)
    delta = np.abs(image-reference)
    region = y[CENTER]
    return dict(rgb_mae=mean(delta), center_rgb_mae=mean(delta[CENTER]),
                center_mean=mean(region), center_rms=round(float(np.mean(np.diff(region,axis=1)**2)**.5), 6),
                center_clip_pct=mean(100*(image[CENTER].max(axis=2)==255)),
                rim=mean(y[RIM]), hollow=mean(y[HOLLOW]), hollow_sd=round(float(y[HOLLOW].std()), 6))


def read(out, key):
    record, = out.glob(key+"-*.json")
    result = read_record(record)
    path = out/key
    verified(path/"study.js", result["inputs"]["observations"]["js"])
    for file, digest in result["result"].items():
        verified(path/file, digest)
    data = json.loads((path/"draws.json").read_text())
    data["sha256"] = result["result"]
    data["script"] = result["inputs"]["observations"]["js"]
    return data


def evaluate(out, names):
    rows = {}
    for seed in SEEDS:
        refs = {view: rgb(out/f"original_{seed}"/f"{view}.png")
                for view in ("study", "near", "mid", "far")}
        for name in names:
            key = f"{name}_{seed}"
            row = read(out, key)
            for view, data in row["frames"].items():
                reference = refs[view]
                image = reference if name == "original" else rgb(out/key/f"{view}.png")
                data.update(frame(image, reference))
                if view == "study" and name in FIRST[:2] and seed == SEEDS[0]:
                    browser = out.parent/"browser"
                    prefix = "baseline" if name == "original" else "D3-06"
                    png, = browser.glob(prefix+"-*.png")
                    data["browser_mae"] = mean(np.abs(image-rgb(png)))
            rows[key] = row
    return rows


def interactions(out, name):
    modes = ("pbr", "scatter", "shadow", "focus")
    results = {}
    for mode in modes:
        changes = {}
        rows = {}
        for geom in ("original", name):
            key = f"{geom}-{mode}_{SEEDS[0]}"
            data = read(out, key)
            image = rgb(out/key/"study.png")
            base = rgb(out/f"{geom}_{SEEDS[0]}"/"study.png")
            changes[geom] = image-base
            data.update(frame(image,base))
            rows[geom] = data
        delta = np.abs(changes[name]-changes["original"])
        results[mode] = dict(rows=rows, difference_mae=mean(delta),
                             difference_p99=float(np.percentile(delta,99)),
                             changed_over_8=int((delta.max(axis=2)>8).sum()))
    return results


if __name__ == "__main__":
    out = Path(sys.argv[1])
    if sys.argv[2:3] == ["--interactions"]:
        rows = interactions(out, sys.argv[3])
    else:
        rows = evaluate(out, FIRST+("indexed",)+tuple(sys.argv[2:]))
    print(json.dumps(rows, indent=2))
