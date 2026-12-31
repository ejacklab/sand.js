"""Check the A1 distance boundary separately from the frozen three-view study."""
import ctypes as ct
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

from motion import (DIAGNOSTIC_SHA, PHASE, VIEWS, es, evaluate, metrics, packed,
                    prepare, sha)
from checks import save

CASES = ("original", "limited", "probe", "ellipse")


def mesa():
    """Headless Mesa, independent of the original ANGLE replay."""
    os.environ["EGL_PLATFORM"] = "surfaceless"
    egl = ct.CDLL("libEGL.so.1")
    gl = ct.CDLL("libGL.so.1")
    gl.glGetString.restype = ct.c_char_p
    egl.eglGetDisplay.restype = egl.eglCreateContext.restype = ct.c_void_p
    display = ct.c_void_p(egl.eglGetDisplay(None))
    if not egl.eglInitialize(display, None, None):
        raise RuntimeError("No surfaceless EGL")
    ctx = ct.c_void_p(egl.eglCreateContext(display, None, None, es.ints(0x3098, 3, es.END)))
    if not ctx or not egl.eglMakeCurrent(display, None, None, ctx):
        raise RuntimeError("Need a configless ES3 context")
    return gl


def main(path):
    with patch.object(es, "start", mesa):
        r = prepare()
    rows = []
    result = dict(scene=r.scene_sha, driver=r.driver, phases=PHASE, rows=rows,
                  diagnostic_sha=DIAGNOSTIC_SHA, runner_sha=sha(Path(__file__).read_bytes()),
                  native_sha=sha(packed(CASES).encode()),
                  reference_sha=sha(packed(("original", "facets")).encode()))
    for factor in (VIEWS["far"], 1.45, 1.50, 1.60):
        near, far = 2000, 9000
        if factor == 1.60:
            # Keep the full patch in view beyond the original far plane.
            far = 18000
            proj = r.initial[0]
            proj[10] = -(far+near)/(far-near)
            proj[14] = -2*far*near/(far-near)
        r.low = 0.
        fields = evaluate(r, factor, CASES)
        ref = fields["ref8"]
        scores = {name: metrics(fields[name], ref) for name in ("original", "limited", "ref4")}
        rows.append(dict(factor=factor, clip=[near, far], minimum_before_clamp=r.low, scores=scores))
        print(factor, scores["limited"], flush=True)
    save(path, (json.dumps(result, indent=2, allow_nan=False)+"\n").encode())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
