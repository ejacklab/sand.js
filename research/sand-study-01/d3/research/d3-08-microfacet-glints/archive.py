"""Create matched strips and ship exact numeric samples for independent checks."""
from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image
from models import MAIN, source
from measure import plate, webp, read
from checks import save, verified
from capture import sha
from motion import VIEWS, metrics, DIAGNOSTIC_SHA


def intensity(x):
    return Image.fromarray(np.rint(255*np.sqrt(np.clip(x/.5,0,1))).astype("uint8")).convert("RGB")


def publish(folder,dest):
    def copy(name,digest=None):
        p = folder/name
        save(dest/name,verified(p,digest) if digest else p.read_bytes())
    for name in ("motion","timing","follow"):
        copy(name+".json")
    motion, timing, follow, frames = [json.loads((dest/(n+".json")).read_text())
                                     for n in ("motion","timing","follow","refine")]
    if any(d["scene"]!=frames["frames"]["original"]["scene"] for d in [motion,timing,follow]):
        raise ValueError("Mixed scene")
    for d in (motion,follow):
        if d.get("diagnostic_sha") != DIAGNOSTIC_SHA:
            raise ValueError("Changed motion diagnostic")
        for key,digest in d["sources"].items():
            if sha(source(key).encode())!=digest:
                raise ValueError("Changed shader")
    extra = {}
    for key,v in follow["views"].items():
        copy("check-"+key+".npz",v["sha"])
    copy("timing.npz",timing["crops_sha"])
    data = np.load(dest/"timing.npz")
    focus,raw = [],[]
    for name in timing["order"]:
        focus.append((name,[Image.fromarray(v) for v in data[name+"focus"]]))
        raw.append((name,[Image.fromarray(v) for v in data[name+"raw"]]))
    headings = ["0 px","+0.25 px","+0.5 px","+0.75 px","+1 px"]
    plate(dest/"focused.webp",focus,headings)
    plate(dest/"encoded.webp",raw,headings)
    distance,seq = [],[]
    for key in VIEWS:
        file = "motion-"+key+".npz"
        verified(folder/file,motion["files"][file])
        patches = dict(np.load(folder/file))
        limited = np.load(dest/("check-"+key+".npz"))["limited"]
        patches["limited"] = limited
        distance.append((key,[intensity(patches[n][0]) for n in
                              ("ref8","original","probe","ellipse","limited")]))
        if key=="middle":
            for n in ("ref8",*MAIN,"limited"):
                seq.append((n,[intensity(v) for v in patches[n]]))
        extra[key] = {n:metrics(patches[n],patches["ref4"]) for n in ("original","limited")}
    plate(dest/"distance.webp",distance,["64 samples","Original","Probe","Ellipse","Limited"])
    plate(dest/"motion.webp",seq,headings)
    save(dest/"sensitivity.json",(json.dumps(extra,indent=2)+"\n").encode())
    for name in ("limited","probe"):
        webp(dest/(name+".webp"),Image.fromarray(read(folder,frames["frames"][name],"focus")))


if __name__ == "__main__":
    publish(Path(sys.argv[1]),Path(sys.argv[2]))
