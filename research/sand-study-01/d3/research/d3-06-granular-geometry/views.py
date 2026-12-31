"""Reuse the Study 02 recorder and draw path, with Mesa EGL for software replay."""
import ctypes as ct
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
D3 = HERE.parents[1]
sys.path[:0] = [str(D3), str(HERE.parent/"d3-02-pbr")]
import experiment
import replay
from modules.common import replace_once


def mesa():
    os.environ["EGL_PLATFORM"] = "surfaceless"
    egl = ct.CDLL("libEGL.so.1")
    gl = ct.CDLL("libGL.so.1")
    gl.glGetString.restype = ct.c_char_p
    egl.eglGetDisplay.restype = egl.eglCreateContext.restype = ct.c_void_p
    display = ct.c_void_p(egl.eglGetDisplay(None))
    if not egl.eglInitialize(display, None, None):
        raise RuntimeError("No surfaceless EGL")
    context = ct.c_void_p(egl.eglCreateContext(display, None, None, replay.ints(0x3098, 3, replay.END)))
    if not context or not egl.eglMakeCurrent(display, None, None, context):
        raise RuntimeError("ES3 context failed")
    return gl


def capture(script, path, sweep, repeats):
    # Each process handles one script. Provide the original recorder a fresh page.
    source, page = experiment.study()
    replay.study = lambda: (script, page.replace(source, script, 1))
    replay.start = mesa
    engine = replay.Replay()
    terrain, lens = engine.draws
    gl = engine.gl
    metadata = dict(driver=engine.driver, scene=engine.scene_sha, frames={})
    original_eye = np.array(terrain["eye"])
    proj = terrain["projection"]
    for name, distance in [("study", 5400), ("near", 1100), ("mid", 5400), ("far", 10800)]:
        if name != "study" and not sweep:
            continue
        fs = terrain["fragment"]
        if name != "study":
            # Keep the origin at the same encoded depth and focus on it.
            terrain["eye"] = (original_eye*distance/5400).tolist()
            terrain["view"][14] = -distance
            near, far = 100, 18000
            proj[10], proj[14] = -(far+near)/(far-near), -2*far*near/(far-near)
            dz = float(terrain["eye"][2]-original_eye[2])
            fs = replace_once(fs, "toEye.z-3500.", f"toEye.z-({dz:.10f})-3500.")
            lens["focus"] = float((original_eye[2]-3500)/3200)
        pid = replay.program(gl, terrain["vertex"], fs)
        times = [[], []]
        for i in range(1+(repeats if name == "study" else min(repeats, 1))):
            for index, program in enumerate((pid, engine.focus)):
                start = perf_counter()
                engine.draw(program, index)
                if i:
                    times[index].append(round(1000*(perf_counter()-start), 3))
        rgb = engine.pixels(1)[:, :, :3]
        if not np.any(rgb) or np.any(rgb[396:756, 664:1384].max(axis=2) == 0):
            raise ValueError(f"Empty frame or missing center coverage at {name}")
        Image.fromarray(rgb).save(path/f"{name}.png", compress_level=1)
        gl.glBindFramebuffer(replay.FRAME, engine.raw[0])
        raw = engine.pixels(0)
        metadata["frames"][name] = dict(eye=terrain["eye"], focus=lens["focus"],
            terrain_ms=times[0], lens_ms=times[1],
            raw_ceiling=int((raw[:,:,:3] == 255).any(axis=2).sum()))
    (path/"draws.json").write_text(json.dumps(metadata))


if __name__ == "__main__":
    path = Path(sys.argv[1])
    capture((path/"study.js").read_text(), path, int(sys.argv[2]), int(sys.argv[3]))
