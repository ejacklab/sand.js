"""Time synchronized terrain draws and keep native pre/post lens crops at each phase."""
import json
from math import ceil
from pathlib import Path
import sys
from statistics import median
from time import perf_counter_ns
import numpy as np
from models import MAIN, source
from frame import compile_scene
from capture import sha
from checks import save
from motion import PHASE
import replay as es


def run(folder,names=MAIN+("limited",),tag="timing",wave="refine"):
    frames = json.loads((folder/(wave+".json")).read_text())["frames"]
    r = es.Replay()
    programs = {}
    for key in names:
        row = frames[key]
        script = source(key)
        if (sha(script.encode())!=row["script_sha"] or r.scene_sha!=row["scene"]
                or r.driver!=row["driver"]):
            raise ValueError("Changed inputs")
        pid = programs[key] = compile_scene(r,script)
        raw,rgb = r.capture(pid)
        if sha(rgb.tobytes())!=row["rgb"]:
            raise ValueError("Warm-up differs "+key)
    cache = {n:[] for n in names}
    times = {n:[] for n in names}
    for i,phase in enumerate(PHASE):
        r.draws[0]["projection"][8] = 2*phase/3031
        for n in names[i:]+names[:i]:
            start = perf_counter_ns()
            r.draw(programs[n])
            times[n].append(round((perf_counter_ns()-start)/1e6,4))
            raw = r.pixels(0)
            r.draw(r.focus,1)
            rgb = r.pixels(1)
            if not i and sha(rgb[:,:,:3].tobytes())!=frames[n]["rgb"]:
                raise ValueError("Zero phase mismatch")
            cache[n].append((raw[424:584,1730:1970,:3].copy(),rgb[287:395,1169:1331,:3].copy()))
        print("phase",phase,flush=True)
    data = dict(phases=PHASE,order=names,scene=r.scene_sha,driver=r.driver,results={})
    for n in names:
        ms = times[n]
        row = dict(ms=ms,median=median(ms),p95=sorted(ms)[ceil(.95*len(ms))-1])
        for j,label in enumerate(("raw","focus")):
            colors = np.stack([v[j] for v in cache[n]]).astype(float)
            off = np.stack([v[j] for v in cache["off"]]).astype(float)
            if label=="raw":
                colors,off = [(v/255.)**2/.45 for v in (colors,off)]
            signal = (colors-off) @ [.2126,.7152,.0722]
            row[label] = dict(mean=float(signal.mean()),rms_change=float(np.mean(
                np.diff(signal,axis=0)**2)**.5),peak=float(signal.max()))
        data["results"][n] = row
    path = folder/(tag+".npz")
    with path.open("xb") as stream:
        np.savez_compressed(stream,**{n+label:np.stack([v[j] for v in cache[n]])
                             for j,label in enumerate(("raw","focus")) for n in names})
    data["crops_sha"] = sha(path.read_bytes())
    save(folder/(tag+".json"),(json.dumps(data,indent=2)+"\n").encode())


if __name__ == "__main__":
    run(Path(sys.argv[1]))
