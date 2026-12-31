"""Offline lens reference. Re-render actual Study 01 geometry from each pupil point."""
import argparse
import ctypes as C
import hashlib
import json
import math
import platform
import subprocess
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from PIL import Image, __version__ as pillow_version

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d3-03-planar-reflection"))
import terrain as t
from terrain import gl

TARGET = (3031, 1704)
OUTPUT = (2048, 1152)
PITCH = .4
SCALE = 5400 * OUTPUT[0] / 1672  # perspective focal length in display pixels


def focus_distance(row):
    """Intersect the original row with the zero-height plane, then take axial depth."""
    v = row * 940.5 - 470.25
    cs = math.sqrt(1 - PITCH**2)
    return 5400 - cs*v/(PITCH + v*cs/5400)


def pupil(radius, count):
    """Fourfold orbits. Two opposite pairs per equal-area annulus."""
    if radius == 0 and count == 1:
        return np.zeros((1, 2))
    if not math.isfinite(radius) or radius < 0 or count < 4 or count % 4:
        raise ValueError("Use nonnegative radius and a positive multiple of four views")
    rings = count // 4
    i = np.arange(rings)
    angle = i * (math.sqrt(5)-1) * math.pi / 4
    r = radius * np.sqrt((i+.5)/rings)
    a = np.column_stack((r*np.cos(angle), r*np.sin(angle)))
    b = np.column_stack((-a[:, 1], a[:, 0]))
    return np.concatenate((a, -a, b, -b))


def subview(offset, focus):
    """Translate along camera X and Y. Keep orientation fixed and shear the frustum."""
    eye, view, proj = t.matrices(PITCH, False)
    eye += offset @ view[:2, :3]
    view[:2, 3] -= offset
    proj[:2, 2] = -proj.diagonal()[:2] * offset / focus
    return eye, view, proj


def projection_error(offsets, focus):
    """Test stationary focus and the signed optical shift on either side in float32."""
    eye, view, proj = t.matrices(PITCH, False)
    max_error = 0.
    for z in (focus, 4400., 6400.):
        world = np.linalg.inv(view) @ np.array([[-420., 0., 600.], [180., 0., -250.],
                                                [-z]*3, [1.]*3])
        centered = proj @ view @ world
        center = centered[:2] / centered[3]
        for offset in offsets:
            _, v, p = subview(offset, focus)
            clip = p.astype('f') @ v.astype('f') @ world.astype('f')
            actual = (clip[:2]/clip[3] - center) * np.array(OUTPUT)[:, None] / 2
            expected = SCALE * offset[:, None] * (1/focus - 1/z)
            max_error = max(max_error, float(abs(actual-expected).max()))
    if max_error > .01:
        raise ValueError(f"Projection shifted by {max_error:.6f} px")
    return max_error


def setup():
    """Use D3-03's dry draw. No pool, reflection, depth filter or cached blur."""
    js, top, tint = t.source_and_surface()
    count = t.terrain(js, top, tint, PITCH, False)
    land = C.c_int()
    gl.glGetIntegerv(0x8B8D, C.byref(land))  # CURRENT_PROGRAM
    raw = t.handle(gl.glGenFramebuffers)
    gl.glBindFramebuffer(t.FRAMEBUFFER, raw)
    tex = t.texture(2, t.RGBA8, *TARGET, t.RGBA, t.U8)
    for param in (0x2800, 0x2801):
        gl.glTexParameteri(t.TEXTURE, param, 0x2601)  # linear
    gl.glFramebufferTexture2D(t.FRAMEBUFFER, t.COLOR, t.TEXTURE, tex, 0)
    depth = t.handle(gl.glGenRenderbuffers)
    gl.glBindRenderbuffer(0x8D41, depth)
    gl.glRenderbufferStorage(0x8D41, 0x81A6, *TARGET)  # depth24
    gl.glFramebufferRenderbuffer(t.FRAMEBUFFER, 0x8D00, 0x8D41, depth)
    if gl.glCheckFramebufferStatus(t.FRAMEBUFFER) != 0x8CD5:
        raise RuntimeError("Incomplete terrain target")
    sample = t.program("""#version 300 es
out vec2 uv;
void main(){
    uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(uv*2.-1.,0.,1.);
}""", """#version 300 es
precision highp float;
uniform highp sampler2D image;
in vec2 uv;
out vec4 linearRGB;
void main(){
    vec3 r=texture(image,uv).rgb;
    linearRGB=vec4(r*r/.45,1.);
}""")
    gl.glUniform1i(gl.glGetUniformLocation(sample, b"image"), 2)
    out = t.handle(gl.glGenFramebuffers)
    gl.glBindFramebuffer(t.FRAMEBUFFER, out)
    tex = t.texture(3, t.RGBA32F, *OUTPUT, t.RGBA, t.FLOAT)
    gl.glFramebufferTexture2D(t.FRAMEBUFFER, t.COLOR, t.TEXTURE, tex, 0)
    if gl.glCheckFramebufferStatus(t.FRAMEBUFFER) != 0x8CD5:
        raise RuntimeError("Incomplete float color target")
    gl.glDisable(0x0BD0)
    gl.glDepthFunc(0x0203)
    gl.glEnable(0x0B44)
    t.check_gl()
    return land.value, count, raw, sample, out


def draw(config, eye, view, proj):
    land, count, raw, sample, out = config
    gl.glUseProgram(land)
    gl.glBindFramebuffer(t.FRAMEBUFFER, raw)
    gl.glViewport(0, 0, *TARGET)
    gl.glEnable(0x0B71)
    gl.glClear(0x4100)
    for name, matrix in ((b"viewMatrix", view), (b"projectionMatrix", proj)):
        values = np.ascontiguousarray(matrix.T, np.float32)
        gl.glUniformMatrix4fv(gl.glGetUniformLocation(land, name), 1, 0,
                              C.c_void_p(values.ctypes.data))
    gl.glUniform3f(gl.glGetUniformLocation(land, b"cameraPosition"), *map(C.c_float, eye))
    gl.glDrawElementsInstanced(4, count, 0x1403, None, 360)
    gl.glDisable(0x0B71)
    gl.glUseProgram(sample)
    gl.glBindFramebuffer(t.FRAMEBUFFER, out)
    gl.glViewport(0, 0, *OUTPUT)
    gl.glDrawArrays(4, 0, 3)
    pixels = np.empty((*OUTPUT[::-1], 4), np.float32)
    gl.glReadPixels(0, 0, *OUTPUT, t.RGBA, t.FLOAT, C.c_void_p(pixels.ctypes.data))
    t.check_gl()
    if not np.isfinite(pixels).all() or pixels[:, :, 0].max() <= 0:
        raise ValueError("Invalid lens view")
    return pixels[::-1, :, :3]


def display(linear):
    shoulder = np.array([.60, .72, .73], dtype=np.float32)
    c = linear/(1 + linear * shoulder)
    return np.rint(255*np.clip(c, 0, 1)**(1/2.2)).astype(np.uint8)


def render(directory, row, radius, samples):
    if not 0 <= row <= 1:
        raise ValueError("Use a normalized focus row")
    focus = focus_distance(row)
    offsets = pupil(radius, samples)
    error = projection_error(offsets, focus)
    display_id, context = t.init_gl()
    config = setup()
    sums = np.zeros((2, *OUTPUT[::-1], 3), np.float32)
    times = []
    for k, offset in enumerate(offsets):
        start = perf_counter()
        sums[int(k >= samples/2)] += draw(config, *subview(offset, focus))
        times.append(round((perf_counter()-start)*1000, 3))
    image = display(sums.sum(0)/samples)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "frame.png"
    Image.fromarray(image).save(path)
    code = [Path(__file__), Path(t.__file__), t.D3.parent/"study.js",
            t.D3/"modules/d3_03_planar_reflection.py", t.D3/"modules/common.py"]
    info = dict(row=row, axial_focus=focus, radius=radius, samples=samples,
                source_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in code},
                python=platform.python_version(), platform=platform.platform(),
                pillow=pillow_version, numpy=np.__version__,
                node=subprocess.check_output(["node","-v"], text=True).strip(),
                version=gl.glGetString(0x1F02).decode(),
                target=TARGET, output=OUTPUT, projection_error_px=error,
                renderer=gl.glGetString(0x1F01).decode(), view_ms=times,
                frame_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    if samples > 1:
        # Disjoint deterministic halves measure sensitivity, not a confidence interval.
        a, b = display(sums/(samples//2))
        delta = abs(a.astype(np.int16)-b)
        info.update(half_mae=float(delta.mean()), half_p95=float(np.percentile(delta, 95)))
    t.egl.eglMakeCurrent(display_id, None, None, None)
    t.egl.eglDestroyContext(display_id, context)
    t.egl.eglTerminate(display_id)
    (directory/"info.json").write_text(json.dumps(info, indent=2)+"\n")
    print(json.dumps(info), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("row", type=float)
    parser.add_argument("radius", type=float)
    parser.add_argument("samples", type=int)
    args = parser.parse_args()
    render(args.directory, args.row, args.radius, args.samples)
