"""Compare pre-focus and displayed pixels. No scores reward brighter water."""
import json
import sys
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

from optics import pool, geometry, fresnel, HEIGHT, WIDTH
from passes import digest
from resolve import MODES

LUMA = np.array([.2126,.7152,.0722])


def adjacent(values, mask, crossing=False):
    pairs = []
    for axis in (0,1):
        a,b = np.moveaxis(values,axis,0),np.moveaxis(mask,axis,0)
        valid = b[:-1]^b[1:] if crossing else b[:-1]&b[1:]
        pairs.append(np.abs(np.diff(a,axis=0))[valid])
    values = np.concatenate(pairs)
    return float(values.mean()) if len(values) else None


def mean(a):
    return float(np.mean(a)) if a.size else None


def times(samples):
    if not samples:
        return None
    return dict(median=float(np.median(samples)),p95=max(samples),samples=samples)


def analyze(state,pitch):
    mask,points,rays,edge = pool(state,pitch)
    g = geometry(state,pitch,mask,points,rays)
    y,x = np.where(mask)
    roi = np.s_[y.min()-48:y.max()+49,x.min()-48:x.max()+49]
    yy = ((np.arange(1152)+.5)*HEIGHT/1152).astype(int)
    xx = ((np.arange(2048)+.5)*WIDTH/2048).astype(int)
    displayed = mask[np.ix_(yy,xx)]
    outside = distance_transform_edt(~displayed)>21
    m = mask[roi]
    distance = distance_transform_edt(m)
    shore = m & (distance<=3)
    inside = distance>3
    depth = -55-np.load(state/"eye/world.npy",mmap_mode="r")[roi][:,:,1]
    shallow = m & (depth<=4)
    c = rays[:,1]
    f = fresnel(c)
    g.update(water_px=int(m.sum()),output_water_px=int(displayed.sum()),
             minimum_clearance=edge,shore_px=int(shore.sum()),shallow_px=int(shallow.sum()),
             mean_F=mean(f),min_F=float(f.min()),max_F=float(f.max()),
             schlick_mae=mean(abs(.02+.98*(1-c)**5-f)))
    # Report where the local silhouette contributes, even when sky dominates the pool.
    bank = np.any(np.load(state/"full/world.npy",mmap_mode="r")[:,::-1]!=0,axis=2)
    visible_bank = displayed & bank[np.ix_(yy,xx)]
    g["output_bank_px"] = int(visible_bank.sum())
    dry = np.load(state/"eye/color.npy",mmap_mode="r")[roi][:,:,:3].astype(float)
    wet = np.load(state/"wet/pool.npy")[:,:,:3].astype(float)
    fringe = (~m) & np.any(dry!=wet,axis=2)
    if np.any((depth[fringe]<-9.01)|(depth[fringe]>0)):
        raise ValueError("Damp region extends outside wet elevation band")
    g["exposed_damp_roi"] = dict(count=int(fringe.sum()),dry_mean=mean(dry[fringe]@LUMA),
                                 damp_mean=mean(wet[fringe]@LUMA),dry_hf=adjacent(dry@LUMA,fringe),
                                 damp_hf=adjacent(wet@LUMA,fringe))
    draws = {}
    for kind in ("eye","half","full","window"):
        info = json.loads((state/kind/"timing.json").read_text())
        draws[kind] = dict(info,ms=times(info["ms"]))
    w = draws["window"]
    x0,y0 = w["left"],HEIGHT-w["height"]-w["bottom"]
    window = np.s_[y0:y0+w["height"],x0:x0+w["width"]]
    full = np.load(state/"full/color.npy",mmap_mode="r")[window]
    crop = np.load(state/"window/color.npy",mmap_mode="r")
    support = mask[:,::-1][window]
    diff = abs(crop.astype(int)-full)
    if support.sum()!=mask.sum():
        raise ValueError("Cropped target misses water")
    g["window"] = dict(different_channels=int((diff!=0).sum()),max_error=int(diff.max()),
                       water_max=int(diff[support].max()),water_changed=int(np.any(diff[support]>0,axis=1).sum()))
    records = {}
    def frame(name):
        return np.array(Image.open(state/name/"frame.png").convert("RGB"))
    raw = {k:np.load(state/k/"pool.npy") for k in ["dry",*MODES]}
    wet = frame("wet")
    reference = frame("reference")
    for name, data in raw.items():
        pixel = frame(name)
        base = "legacy-off" if name.startswith("legacy") else "wet"
        timer = json.loads((state/name/"timing.json").read_text())
        before = data[:,:,:3].astype(float)
        light = (before/255)**2/.45 @ LUMA
        match = name+"-reference" if name in ("rough","narrow","guarded") else "reference"
        if name.endswith("-reference"):
            match = name
        smooth = np.abs(pixel[displayed].astype(float)-reference[displayed])
        d = np.abs(before-raw["reference"][:,:,:3])
        change = pixel.astype(np.int16)-(wet if base=="wet" else frame(base))
        control = json.loads((state/base/"timing.json").read_text())
        if name!="dry" and control["outside_hash"]!=timer["outside_hash"]:
            raise ValueError(f"Raw color or depth changed outside water in {name}")
        row = dict(outside_hash=timer["outside_hash"],
                   bank_mae=mean(abs(pixel[visible_bank].astype(float)-reference[visible_bank])),
                   display_max=int(smooth.max()),display_changed=int(np.any(pixel!=reference,axis=2).sum()),
                   frame_sha256=digest(state/name/"frame.png"),
                   resolve_ms=times(timer["resolve_ms"]),focus_ms=times(timer["focus_ms"]),
                   mean_display=mean(pixel[displayed] @ LUMA),
                   control_mae=mean(abs(change[displayed])),
                   smooth_mae=mean(smooth),smooth_p95=float(np.percentile(smooth,95)),
                   matched_mae=mean(abs(pixel[displayed].astype(float)-frame(match)[displayed])),
                   shore_raw_mae=mean(d[shore]),inner_raw_mae=mean(d[inside]),
                   shore_step=adjacent(before@LUMA,m,True),hf=adjacent(light,m),
                   shallow_hf=adjacent(light,shallow),interior_hf=adjacent(light,inside),
                   clipped=int(np.any(pixel[displayed]==255,axis=1).sum()),
                   outside_water_in_crop=int(np.any((data!=raw[base])[~m],axis=1).sum()),
                   distant_changes=int(np.any(change[outside]!=0,axis=1).sum()),
                   damp_changes_beyond_crop=timer["changed_beyond_roi"])
        if name!="dry" and (row["distant_changes"] or row["outside_water_in_crop"]):
            raise ValueError(f"Leak {name}: {row}")
        records[name]=row
    if pitch==.4:
        original = np.array(Image.open("../../../Sand-Study-01.png").convert("RGB"))
        result = subprocess.check_output([sys.executable,"-B","original.py",state],text=True)
        g["direct_probe"] = json.loads(result)
        delta = abs(frame("dry").astype(float)-original)
        g["published_dry"] = dict(mae=mean(delta), maximum=float(delta.max()),
                                  p99=float(np.percentile(delta,99)),channels_over_10=int((delta>10).sum()))
    return dict(geometry=g,draws=draws,results=records)


def check(obs):
    report = analyze(Path(obs["state"]),obs["pitch"])
    g = report["geometry"]
    if g["cpu_mismatches"]>.02*g["rays"] or g["mirror_reprojection_max_px"]>1 or g["minimum_clearance"]<=0:
        raise ValueError("Full-size geometry check failed")
    return report
