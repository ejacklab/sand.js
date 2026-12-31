"""Audit actual placement attempts, winning labels and shaded terrain before rasterization."""
from pathlib import Path
import subprocess

import numpy as np
from scipy.spatial import cKDTree

from capture import sha
from modules.common import replace_once
from variants import GRAIN

W, H = 2304, 2560
COUNT = 1032192


def sample(script):
    code = script.split("function render(){")[0]
    code = replace_once(code, GRAIN, """
  let id=0;
  const marks=new Float64Array(9*(1032192+10)), labels=new Uint32Array(W*H);
  """ + GRAIN + """
    marks.set([x,y,rx,ry,rz,angle,albedo,warmth,seed],9*id++);""")
    code = replace_once(code, "if(h>top[p]){", "if(h>top[p]){labels[p]=id;")
    code = replace_once(code, "return {top,tint};", """
  if(id!==1032192+10)throw Error('Attempt count changed');
  for(const a of [marks,labels,bed,top,tint,new Int32Array([seed])]){
    process.stdout.write(Buffer.from(a.buffer));
  }
  return {top,tint};""")
    js = "const document={querySelector:()=>null};\n"+code+"\nmakeSurface();"
    data = subprocess.check_output(["node", "-e", js])
    offset = 0
    arrays = []
    for shape, dtype in [((COUNT+10, 9), "f8"), ((H,W), "u4"), ((H,W), "f4"),
                         ((H,W), "f4"), ((H,W,4), "u1"), ((1,), "i4")]:
        a = np.frombuffer(data, dtype, int(np.prod(shape)), offset).reshape(shape)
        arrays.append(a)
        offset += a.nbytes
    if offset != len(data):
        raise ValueError("Unexpected diagnostic length")
    return arrays


def quantiles(x):
    return np.round(np.percentile(x, [10, 50, 90, 99]), 6).tolist()


def corr(a, b):
    return round(float(np.corrcoef(a.ravel(), b.ravel())[0,1]), 6)


def spatial(marks):
    x, y, rx, ry, height, angle = marks[:COUNT, :6].T
    radius = np.sqrt(rx*ry)
    axis = angle + (ry > rx)*np.pi/2
    # Full index, deterministic evenly spaced subset of queries, no periodic edges.
    xy = marks[:COUNT, :2].copy()
    ids = np.arange(0, COUNT, 5)
    dist, index = cKDTree(xy).query(xy[ids], k=2)
    near = index[:, 1]
    separation = dist[:, 1]/(radius[ids]+radius[near])
    direction = np.arctan2(y[near]-y[ids], x[near]-x[ids])
    tiles = (y//64).astype(int)*(W//64)+(x//64).astype(int)
    mass = np.bincount(tiles, weights=radius)/np.bincount(tiles)
    # Axis-aligned occupancy autocorrelation of center counts in 1-cell bins.
    counts = np.bincount(y.astype(int)*W+x.astype(int), minlength=H*W).reshape(H,W)
    ac = []
    for lag in range(1, 13):
        ac.append(round(float(((counts[:,:-lag]*counts[:,lag:]).mean()+
                               (counts[:-lag]*counts[lag:]).mean())*.5/counts.mean()**2-1), 6))
    return dict(diameter_cells=quantiles(2*radius), aspect=quantiles(np.minimum(rx,ry)/np.maximum(rx,ry)),
                height_over_radius=quantiles(height/(radius*1.13)),
                major_axis_R=round(float(abs(np.mean(np.exp(2j*axis)))), 6),
                nearest_cells=quantiles(dist[:, 1]), nearest_ratio=quantiles(separation),
                close_fraction=round(float((separation < .5).mean()), 6),
                neighbor_corr=corr(radius[ids], radius[near]),
                tile_radius_cv=round(float(mass.std()/mass.mean()), 6),
                fourfold_R=round(float(abs(np.mean(np.exp(4j*direction)))), 6),
                count_excess=ac)


def check(obs):
    script = Path(obs["path"], "study.js").read_bytes()
    if sha(script) != obs["js"]:
        raise ValueError("Changed script")
    marks, labels, bed, top, tint, seed = sample(script.decode())
    if not np.isfinite(top).all() or not np.isfinite(marks).all():
        raise ValueError("Invalid surface")
    winners = np.bincount(labels.ravel(), minlength=len(marks)+1)[1:COUNT+1]
    residual = top-bed
    stats = spatial(marks)
    stats.update(exposed=int((winners>0).sum()), singletons=int((winners==1).sum()),
                 covered=round(float(winners.sum()/labels.size), 6),
                 height_sd=round(float(residual.std()), 6),
                 dark_fraction=round(float((tint[:,:,3] == 0).mean()), 6),
                 mean_ao=round(float(tint[:,:,2].mean()), 6))
    for step in [1, 4, 16, 64]:
        rms = np.sqrt(np.mean((residual[:,step:]-residual[:,:-step])**2))
        stats[f"rms_{step}"] = round(float(rms), 6)
    attrs = marks.copy()
    attrs[:,:2] %= 1
    stats.update(center_sha=sha(marks[:,:2].tobytes()), marks_sha=sha(attrs),
                 chips_sha=sha(marks[COUNT:]), bed_sha=sha(bed), seed=int(seed[0]),
                 top_sha=sha(top), tint_sha=sha(tint), winner_sha=sha(labels))
    return stats
