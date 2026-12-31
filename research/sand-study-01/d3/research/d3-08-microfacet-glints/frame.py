"""SRR checker. Input is the exact script consumed by the replay."""
from io import BytesIO
from pathlib import Path
import time
import numpy as np
from PIL import Image
from models import D3
import replay
from checks import save, verified
from capture import sha

engine = None


def renderer():
    global engine
    if engine is None:
        engine = replay.Replay()
    return engine


def compile_scene(r, js):
    if "cameraPosition-toEye" in js:
        # The WebGL built-in is in both stages in Three.js. The GLES
        # replay's header declares it only for the vertex shader.
        start = r.source.index(r.draws[0]["fragment"])
        js = js[:start]+"uniform vec3 cameraPosition;\n"+js[start:]
    return r.compile(js)


def check(obs):
    folder = Path(obs["folder"])
    js = verified(folder/obs["script"],obs["sha"]).decode()
    # Keep the context on the calling process's single render thread.
    r = renderer()
    pid = compile_scene(r,js)
    begin = time.perf_counter()
    raw, rgb = r.capture(pid)
    elapsed = time.perf_counter()-begin
    files = {}
    for suffix, data in (("raw",raw),("focus",rgb)):
        stream = BytesIO()
        Image.fromarray(data).save(stream,"PNG",compress_level=2)
        path = folder/(obs["script"][:-3]+"-"+suffix+".png")
        save(path,stream.getvalue())
        files[path.name] = sha(stream.getvalue())
    if obs["name"]=="original":
        ref = np.array(Image.open(D3.parent/"Sand-Study-01.png").convert("RGB"))
        if not np.array_equal(ref,rgb):
            raise ValueError("Published baseline mismatch")
    r.gl.glDeleteProgram(pid)
    return dict(files=files,driver=r.driver,scene=r.scene_sha,seconds=round(elapsed,4),
                rgb=sha(rgb.tobytes()),alpha=sha(raw[:,:,3].tobytes()))
