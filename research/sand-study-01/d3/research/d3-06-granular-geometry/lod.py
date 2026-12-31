"""Isolated cap sampling experiment. All lengths except grid coordinates are world units."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiment import study
from modules.common import replace_once

CELL = 1.13
SCALE = {d: (2048/1672)*5400/d for d in (1100, 5400, 10800)}


def marks():
    # Stop after capturing the actual call arguments. Earlier stamps consume jitter RNG.
    js = study()[0].split("function render(){")[0]
    hook = "function grain(x,y,rx,ry,rz,angle,albedo,warmth) {"
    js = replace_once(js, hook, hook + """
    collected.push([x,y,rx,ry,rz,angle]);
    if(collected.length===256)throw collected;""")
    js = "const document={querySelector:()=>null}, collected=[];\n" + js + """
    try{makeSurface()}catch(e){if(e!==collected)throw e;}
    console.log(JSON.stringify(collected));"""
    return np.array(json.loads(subprocess.check_output(["node", "-e", js])))


def cap(d, rz):
    return np.maximum(0, rz*(.76*np.sqrt(np.maximum(0, d))+.24*d)-.32)


def normal(dx, dz):
    n = np.stack((-dx, np.ones_like(dx), -dz))
    return n/np.linalg.norm(n, axis=0)


def interpolate(grid, x, z):
    # Study's triangles meet along the diagonal from (0,1) to (1,0).
    i, j = np.floor(x).astype(int), np.floor(z).astype(int)
    a, b = x-i, z-j
    h = np.maximum(0, a+b-1)
    return ((1-a-b+h)*grid[j, i] + (a-h)*grid[j, i+1]
            + (b-h)*grid[j+1, i] + h*grid[j+1, i+1])


def sample(mark, factor):
    x, z, rx, rz, height, angle = mark
    c, s = np.cos(angle), np.sin(angle)
    extent = int(np.ceil(factor*max(rx, rz)))+3
    origin = np.floor(np.array([x, z])*factor)-extent
    cx, cz = x*factor-origin[0], z*factor-origin[1]
    axis = np.arange(2*extent+1)
    dx, dz = (axis-cx)/factor, (axis[:, None]-cz)/factor
    grid = cap(1-((c*dx+s*dz)/rx)**2-((c*dz-s*dx)/rz)**2, height)

    # At a fixed x the triangle envelope peaks on either row or diagonal edges.
    t = np.linspace(-1, 1, 129)
    columns = cx+factor*t*np.hypot(c*rx, s*rz)
    i = np.floor(columns).astype(int)
    a = columns-i
    rows = (1-a)*grid[:, i]+a*grid[:, i+1]
    diagonal = (1-a)*grid[1:, i]+a*grid[:-1, i+1]
    profile = np.maximum(rows.max(axis=0), diagonal.max(axis=0))
    error = np.max(np.abs(profile-cap(1-t*t, height)))
    if height <= .32:
        return error, [], False

    # Solve .24 q² + .76 q = .32/height for q=sqrt(d) at the bed.
    q = .64/height/(.76+np.sqrt(.76**2+.96*.32/height))
    r = np.sqrt((np.arange(4)+.5)/4*(1-q*q))[:, None]
    theta = np.arange(8)*np.pi/4
    u, v = r*np.cos(theta), r*np.sin(theta)
    f = -2*height*(.38/np.sqrt(1-u*u-v*v)+.24)/CELL
    exact = normal(f*(c*u/rx-s*v/rz), f*(s*u/rx+c*v/rz))
    gx, gz = cx+factor*(c*u*rx-s*v*rz), cz+factor*(s*u*rx+c*v*rz)
    gz_grid, gx_grid = np.gradient(grid, CELL/factor)
    sampled = normal(interpolate(gx_grid, gx, gz), interpolate(gz_grid, gx, gz))
    degrees = np.degrees(np.arccos(np.clip((exact*sampled).sum(axis=0), -1, 1)))
    return error, degrees.ravel(), bool(grid.max() == 0)


def report():
    grains = marks()
    assert grains.shape == (256, 6)
    rows = {}
    for factor in (1, 2, 4, 8):
        errors, angles, missed = zip(*(sample(mark, factor) for mark in grains))
        p50, p95 = np.percentile(errors, [50, 95])
        rows[factor] = dict(max_error_world_p50=p50, max_error_world_p95=p95,
                            p95_px={d: p95*scale for d, scale in SCALE.items()},
                            angles_deg_p50_p95=np.percentile(np.concatenate(angles), [50, 95]).tolist(),
                            missed=sum(missed), triangles=11796480*factor**2,
                            texture_MiB=45*factor**2)
    radius = np.median(np.sqrt(grains[:, 2]*grains[:, 3]))*CELL
    gap = radius*(1-np.sqrt(1-.8**2))
    return dict(attempts=len(grains), exposed=int((grains[:, 4] > .32).sum()), grids=rows,
                sphere_radius=radius, gap_world=gap, gap_px={d: gap*k for d, k in SCALE.items()})


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
