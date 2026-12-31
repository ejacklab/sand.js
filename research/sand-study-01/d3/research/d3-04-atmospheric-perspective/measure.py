"""Recompute distance-masked image metrics, including failed trials."""
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from setup04 import HERE
from checks import verified, save
from capture import sha
from variants import code

ZONES = {"near": (0, 200), "middle": (200,1500), "far": (2500,15000)}
BANK = np.s_[390:460,270:650]
SOFT = np.s_[860:1020,640:1040]
SHELL = np.s_[120:260,1650:1950]
WEIGHTS = np.array([.2126,.7152,.0722])


def rnd(x):
    return round(float(x), 6)


def detail(y, mask=None):
    def axis(a, m):
        diff = np.abs(np.diff(a,axis=0))
        return (diff[m[:-1] & m[1:]] if m is not None else diff).mean()
    return rnd((axis(y, mask)+axis(y.T, None if mask is None else mask.T))/2)


def close(rgb, base):
    y = rgb @ WEIGHTS
    hollow = y[350:400,515:770]
    rim = y[245:285,515:770]
    row = dict(rim=rnd(rim.mean()), hollow=rnd(hollow.mean()),
               contrast=rnd(rim.mean()-hollow.mean()), std=rnd(hollow.std()))
    for name, box in [("bank",BANK),("foreground",SOFT),("shell",SHELL)]:
        row[name] = dict(detail=detail(y[box]), mae=rnd(np.abs(rgb[box]-base[box]).mean()))
    return row


def landscape(rgb, base, distance):
    y = rgb @ WEIGHTS
    row = {}
    for name, (lo,hi) in ZONES.items():
        mask = (lo <= distance) & (distance < hi)
        if mask.sum() < 10000:
            raise ValueError("Insufficient "+name+" terrain")
        row[name] = dict(n=int(mask.sum()), m=rnd(distance[mask].mean()), detail=detail(y, mask),
                         mean_rgb=np.round(rgb[mask].mean(0),4).tolist(),
                         mae=rnd(np.abs(rgb[mask]-base[mask]).mean()))
    sky = distance >= 15000
    if not np.array_equal(rgb[sky], base[sky]):
        raise ValueError("Changed sky")
    up, down = distance[:-1], distance[1:]
    edge = (up > down*1.3) & (up < 15000) & (down >= 200)
    horizon = sky[:-1] & ~sky[1:]
    for label, mask in [("ridge", edge), ("skyline", horizon)]:
        jump = np.diff(y, axis=0)[mask]
        row[label] = dict(n=len(jump), mean_abs=rnd(np.abs(jump).mean()),
                          signed=rnd(jump.mean()))
    return row


def image(path):
    return np.array(Image.open(path).convert("RGB"), dtype=float)


def measure(folder, wave):
    report = json.loads((folder/(wave+".json")).read_text())
    result = {}
    for key, obs in report["results"].items():
        scene, control, name = key.split("-")
        for path, digest in obs["files"].items():
            verified(folder/path, digest)
        rgb = image(folder/(key+".png"))
        base = image(folder/(scene+"-"+control+"-clear.png"))
        delta = np.abs(rgb-base)
        if scene == "study":
            row = close(rgb,base)
        else:
            row = landscape(rgb,base,np.load(folder/"distance.npy"))
        row.update(rgb_sha=obs["rgb_sha"], files=obs["files"], scene_sha=obs["scene_sha"],
                   script_sha=obs["script_sha"], capture_s=obs["seconds"],
                   mae=rnd(delta.mean()), changed=int((delta.max(2)>0).sum()),
                   clip_pct=rnd(100*(rgb.max(2)==255).mean()),
                   added=sum(bool(line.strip()) for line in code(scene,name).splitlines()))
        result[key] = row
        print(key, row["mae"], (row["contrast"],row["std"],row["bank"]["detail"]) if scene=="study"
              else [row[k]["detail"] for k in ZONES]+[row["ridge"]["mean_abs"]])
    return dict(environment=report["environment"], driver=obs["driver"], wave=wave,
                packet=report["packet"], results=result)


if __name__ == "__main__":
    folder, wave = Path(sys.argv[1]),sys.argv[2]
    summary = measure(folder, wave)
    save(Path(sys.argv[3]), (json.dumps(summary,indent=2)+"\n").encode())
