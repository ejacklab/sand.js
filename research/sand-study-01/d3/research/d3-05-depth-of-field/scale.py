"""Scale hypotheses and a matched airlight interaction, all on the same Study cache."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

import build
from gpu import Lens
from score import gradient, Y, P, compare
from trials import digest


def render_set(raw, out, name, radius):
    lens = Lens(raw)
    frames = {}
    for mode in ("off","disc"):
        lens.use(mode,.352,radius,52)
        lens.draw()
        pixels = lens.read()
        path = out/(name+"-"+mode+".png")
        Image.fromarray(pixels).save(path)
        frames[mode] = pixels
    return frames


def area(frame, box):
    x,y,w,h = box
    a = frame[y:y+h,x:x+w]@Y
    return dict(mean=float(a.mean()),contrast=float(a.std()),
                gradient=gradient(a,np.ones_like(a,bool)),peak=float(a.max()))


def run(cache, out):
    out.mkdir(parents=True,exist_ok=True)
    raw = np.load(cache/"color.npy")
    world = np.load(cache/"world.npy",mmap_mode="r")
    z = 5400-.4*world[:,:,1]-np.sqrt(.84)*world[:,:,2]
    ax = build.plane(.352)
    sensor_distance = 36*5400/1672
    report = {}
    boxes = {"grain":[1545,372,25,25],"bank":[492,372,158,94],
             "background":[1100,20,600,112],"foreground":[375,900,960,140]}
    for name,mm_per_unit,f_number in (("macro",.1,16),("near",1,2),("landscape",100,8)):
        s = ax*mm_per_unit
        f = 1/(1/sensor_distance+1/s)
        r = f/(2*f_number*mm_per_unit)
        blur = abs(P*r*(1/z-1/ax))
        frames = render_set(raw,out,name,r)
        report[name] = dict(mm_per_unit=mm_per_unit,f_number=f_number,focus_mm=s,
                            focal_mm=f,magnification=sensor_distance/s,radius=r,
                            max_radius_px=float(blur.max()),subpixel=float((blur<.5).mean()),
                            difference=compare(frames["disc"],frames["off"]),
                            areas={k:{b:area(a,box) for b,box in boxes.items()} for k,a in frames.items()})
    # Factorial check on a copy. The original alpha and terrain stay fixed.
    t = np.exp(-.00022*np.maximum(z-4400,0))[:,:,None]
    haze = raw.copy()
    base = (raw[:,:,:3]/255)**2/.45
    mixed = t*base+(1-t)*[.18,.22,.25]
    haze[:,:,:3] = np.rint(255*np.sqrt(.45*mixed)).clip(0,255).astype(np.uint8)
    for name,source in (("clear",raw),("haze",haze)):
        frames = render_set(source,out,name,32)
        report[name] = {k:{b:area(a,box) for b,box in boxes.items()} for k,a in frames.items()}
    report["boxes"] = boxes
    report["frames"] = {p.name:digest(p) for p in sorted(out.glob("*.png"))}
    (out/"scale.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
