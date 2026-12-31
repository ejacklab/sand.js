"""Measurements against mesh subviews, the pinhole, and actual cached depth."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import maximum_filter, minimum_filter

import build
from trials import KEYS, ROWS, RADII, REFERENCES, digest, tag

P = 5400*2048/1672
Y = np.array([.2126,.7152,.0722],np.float32)


def read(path):
    with Image.open(path) as im:
        if im.size!=(2048,1152):
            raise ValueError("Resolution mismatch")
        return np.array(im.convert("RGB"))


def compare(a,b):
    error = abs(a.astype(np.int16)-b)
    return dict(mae=float(error.mean()),p95=float(np.percentile(error,95)),peak=int(error.max()))


def gradient(a,mask):
    total,n = 0.,0
    for axis in (0,1):
        x,m = np.moveaxis(a,axis,0),np.moveaxis(mask,axis,0)
        values = abs(x[1:]-x[:-1])[m[1:]&m[:-1]]
        total += values.sum(dtype=float)
        n += values.size
    return float(total/n) if n else None


def optical_masks(cache):
    hit = np.load(cache/"world.npy",mmap_mode="r")
    alpha = np.load(cache/"color.npy",mmap_mode="r")[:,:,3].astype(float)/255
    true = 5400-.4*hit[:,:,1]-np.sqrt(.84)*hit[:,:,2]
    slope = (.5-(np.arange(len(alpha))+.5)/len(alpha))*940.5/5400
    reconstructed = (3500+3200*alpha)/(np.sqrt(.84)+.4*slope[:,None])
    delta = abs(reconstructed-true)
    stats = dict(axial_min=float(true.min()),axial_max=float(true.max()),
                 depth_p50=float(np.median(delta)),depth_max=float(delta.max()),
                 radius_error_max=float((32*P*abs(1/reconstructed-1/true)).max()))
    if stats["depth_max"]>14.3 or true.min()<4400:
        raise ValueError("Depth quantization or near search bound violated")
    sample = np.ix_(((np.arange(1152)+.5)*1704/1152).astype(int),
                    ((np.arange(2048)+.5)*3031/2048).astype(int))
    edge = maximum_filter(true,3)-minimum_filter(true,3)>40
    return true[sample],maximum_filter(edge[sample],7),stats


def metrics(work, cache, refs):
    z,edge,stats = optical_masks(cache)
    pin = read(work/"off/352-32.png")
    pin_y = pin@Y
    control = read(work/"original/352-32.png")
    original = read(build.D3.parent/"Sand-Study-01.png")
    stats["dry"] = compare(control,original)
    stats["off"] = compare(pin,read(refs/"352-0/frame.png"))
    stats["convergence"] = compare(read(refs/"352-32/frame.png"),read(refs/"352-32-128/frame.png"))
    inside = np.zeros(z.shape,bool)
    inside[20:-20,20:-20] = True
    highlights = pin_y>=np.quantile(pin_y,.99)
    data = {}
    for row in ROWS:
        for radius in RADII:
            key = tag(row,radius)
            coc = P*radius*(1/z-1/build.plane(row))
            masks = dict(crop=inside,margin=~inside,near=inside&(coc>2),far=inside&(coc< -2),
                         focus=inside&(abs(coc)<=.5),boundary=inside&edge,glints=inside&highlights)
            base = gradient(pin_y,masks["focus"])
            info = dict(support={k:int(m.sum()) for k,m in masks.items()},plane=build.plane(row),
                        min_coc=float(coc.min()),max_coc=float(coc.max()),pin_gradient=base,methods={})
            targets = {str(n):read(refs/tag(row,radius,n)/"frame.png") for y,r,n in REFERENCES
                       if row==y and radius==r}
            info["reference_difference"] = compare(targets["32"],targets["128"])
            points = {"180-32":[(50,36),(506,426),(383,122)],"352-32":[(650,467),(1557,384)]}.get(key,[])
            for name in KEYS:
                path = work/name/(key+".png")
                a = read(path)
                luminance = a@Y
                if name=="off" and not np.array_equal(a,pin):
                    raise ValueError("Pinhole changed")
                obs = dict(sha256=digest(path),focus_gradient_ratio=gradient(luminance,masks["focus"])/base,
                           focus_pin_mae=float(abs(luminance-pin_y)[masks["focus"]].mean()),
                           glint_y=float(luminance[384,1557]),clipped=int((a.max(axis=2)==255).sum()),
                           local_change=compare(a,read(work/"original"/(key+".png")))["mae"])
                for n,ref in targets.items():
                    e = abs(a.astype(np.int16)-ref)
                    details = {k:float(e[m].mean()) if m.any() else None for k,m in masks.items()}
                    details.update(p95=float(np.percentile(e[inside],95)),peak=int(e[inside].max()),
                                   bias=float(((luminance-ref@Y)[masks["glints"]]).mean()))
                    if points and n=="128":
                        details["spots"] = {f"{x},{y}":dict(
                            rgb=a[y,x].tolist(),target=ref[y,x].tolist(),
                            patch_mae=float(e[y-6:y+7,x-6:x+7].mean())) for x,y in points}
                    obs[n] = details
                info["methods"][name] = obs
            data[key]=info
            print(key,"done",flush=True)
    return dict(depth=stats,cases=data)


if __name__=="__main__":
    out,cache,refs = map(Path,sys.argv[1:])
    report = metrics(out,cache,refs)
    (out/"results.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
