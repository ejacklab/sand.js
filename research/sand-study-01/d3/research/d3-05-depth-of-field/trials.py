"""One independent SRR job per lens, chart, mesh reference or cache."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

import build
from gpu import Lens

ROWS = (.18, .352, .75)
RADII = (12, 32)
KEYS = (*build.STANDARD, "layers-64", "pyramid-64", "guard-64", "disc-52", "disc-64", "selective-64",
        "closest-64", "mixed-64", "silhouette-52", "masked-52", "masked-64", "filtered-52",
        "bounded-52", "bounded-64", "bounded_filter-52",
        "combined-52", "combined-64", "combined_filter-52")
REFERENCES = ((.352,0,1), *((y,r,n) for n in (32,128) for y in ROWS for r in RADII))


def tag(row, radius, samples=32):
    return f"{int(round(row*1000))}-{radius}"+("-128" if samples==128 else "")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def lens_key(name):
    mode,_,count = name.partition("-")
    return mode,int(count or 32)


def prepare_cache(folder):
    if not folder.exists():
        subprocess.run([sys.executable,"-B",build.NATIVE/"terrain.py",folder,".4","1","0"],check=True)
    meta = json.loads((folder/"timing.json").read_text())
    if meta["pitch"]!=.4 or meta["mirror"] or meta["scale"]!=1 or meta["triangles"]!=11796480:
        raise ValueError("Wrong view")
    raw = np.load(folder/"color.npy",mmap_mode="r")
    if raw.shape!=(1704,3031,4) or raw.dtype!=np.uint8:
        raise ValueError("Expected the original RGBA8 target")
    return ["color.npy","world.npy","timing.json"]


def reference(folder, case, expected):
    row,radius,count = case
    if not folder.exists():
        subprocess.run([sys.executable,"-B","aperture.py",folder,*map(str,case)],check=True)
    info = json.loads((folder/"info.json").read_text())
    if (info["row"],info["radius"],info["samples"])!=tuple(case):
        raise ValueError("Reference parameters changed")
    if (abs(info["axial_focus"]-build.plane(row))>1.e-6 or info["projection_error_px"]>.01
            or info["frame_sha256"]!=digest(folder/"frame.png") or len(info["view_ms"])!=count):
        raise ValueError("Invalid aperture reference")
    if info["source_sha256"]!=expected:
        raise ValueError("Wrong mesh or reference source")
    return ["info.json","frame.png"]


def frames(folder, cache, name):
    mode,taps = lens_key(name)
    lens = Lens(np.load(cache/"color.npy"))
    paths = []
    for radius in RADII:
        html = build.write(folder,mode,radius,taps)
        paths.append(html.name)
        for row in ROWS:
            lens.use(mode,row,radius,taps)
            lens.draw()
            image = lens.read()
            if image.shape!=(1152,2048,3) or not image.any():
                raise ValueError("Empty render")
            path = folder/(tag(row,radius)+".png")
            # A fresh wave can share unchanged PNGs. Render and compare every byte
            # before accepting an existing frame. Never replace earlier evidence.
            data = BytesIO()
            Image.fromarray(image).save(data,format="PNG",compress_level=1)
            if path.exists():
                if path.read_bytes()!=data.getvalue():
                    raise ValueError("Existing frame differs. Choose fresh output.")
            else:
                path.write_bytes(data.getvalue())
            paths.append(path.name)
    return paths


def check(obs):
    folder = Path(obs["folder"])
    job = obs["job"]
    if job=="cache":
        files = prepare_cache(folder)
    elif job=="reference":
        files = reference(folder,obs["case"],obs["reference_sources"])
    elif job=="chart":
        subprocess.run([sys.executable,"-B","chart.py",folder,*KEYS],check=True)
        files = ["chart.json",*(k+".npy" for k in KEYS)]
    elif job=="frame":
        files = frames(folder,Path(obs["cache"]),obs["mode"])
    else:
        raise ValueError("Unknown job")
    return {file:digest(folder/file) for file in files}
