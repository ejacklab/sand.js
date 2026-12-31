"""Warm, synchronized timings of the terrain pass. Each method visits each slot."""
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

from setup04 import HERE
from capture import sha
from checks import save
from render import prepare, source
from terrain import VERT
import replay as es
from variants import CASES, MORE


def benchmark(folder, scene, reduced=False):
    rows = {}
    waves = ("models", "refine") if scene == "dunes" else ("models",)
    for wave in (waves+("simplify",) if reduced else waves):
        rows.update(json.loads((folder/(wave+".json")).read_text())["results"])
    renderer = prepare(scene,folder)
    names = CASES+MORE if scene == "dunes" else CASES
    if reduced:
        if scene != "dunes":
            raise ValueError("Single-step comparison uses the landscape only")
        names = ("clear", "uniform", "layer", "angled", "one", "directional", "four")
    programs = {}
    for name in names:
        script = source(scene,name,"normal")
        row = rows[f"{scene}-normal-{name}"]
        if (row["driver"] != renderer.driver or row["scene_sha"] != renderer.scene_sha
                or row["script_sha"] != sha(script.encode())):
            raise ValueError("Different study or renderer")
        if scene == "study":
            pid = renderer.compile(script)
            _, rgb = renderer.capture(pid)
        else:
            pid = es.program(renderer.gl,VERT,script)
            renderer.draw(pid)
            from terrain import W, H
            import numpy as np
            rgba = np.empty((H,W,4),np.uint8)
            renderer.gl.glReadPixels(0,0,W,H,es.RGBA,es.BYTE,es.POINTER(rgba.ctypes.data))
            es.check(renderer.gl)
            rgb = rgba[::-1,:,:3]
        if sha(rgb.tobytes()) != row["rgb_sha"]:
            raise ValueError(f"Warm-up mismatch {name}")
        programs[name] = pid

    samples = {name:[] for name in names}
    for i in range(len(names)):
        for name in names[i:]+names[:i]:
            start = perf_counter_ns()
            renderer.draw(programs[name])
            samples[name].append(round((perf_counter_ns()-start)*1e-6,3))
        print(scene,i+1,flush=True)
    results = {}
    for name, times in samples.items():
        paired = [t-b for t,b in zip(times, samples["clear"])]
        results[name] = dict(ms=times, median_ms=round(median(times),4),
                             p95_ms=sorted(times)[ceil(.95*len(times))-1],
                             paired_ms=round(median(paired),4))
    return dict(order=names,driver=renderer.driver,scene=renderer.scene_sha,results=results)


if __name__ == "__main__":
    data = benchmark(Path(sys.argv[1]),sys.argv[2],"--reduced" in sys.argv)
    save(Path(sys.argv[3]), (json.dumps(data,indent=2)+"\n").encode())
