"""Replay the pinned terrain passes with Mesa GLES 3. Each invocation owns one context."""
import argparse
import ctypes as C
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter

import numpy as np

D3 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(D3))
from modules.d3_03_planar_reflection import apply

gl = C.CDLL("libGLESv2.so.2")
gl.glGetString.restype = C.c_char_p
egl = C.CDLL("libEGL.so.1")
egl.eglGetDisplay.restype = egl.eglCreateContext.restype = C.c_void_p
RGBA, U8, FLOAT = 0x1908, 0x1401, 0x1406
RGBA8, RGBA32F, RED, R32F = 0x8058, 0x8814, 0x1903, 0x822E
TEXTURE, FRAMEBUFFER, COLOR = 0x0DE1, 0x8D40, 0x8CE0
HEIGHT, WIDTH = 2560, 2304


def init_gl():
    """Open Mesa's surfaceless platform. EGL_KHR_no_config_context is required."""
    os.environ["EGL_PLATFORM"] = "surfaceless"
    display = C.c_void_p(egl.eglGetDisplay(None))
    if not egl.eglInitialize(display, None, None):
        raise RuntimeError(f"EGL initialization failed {egl.eglGetError():#x}")
    # Default client API is OpenGL ES. Request ES 3 and terminate the attribute list.
    attrs = (C.c_int * 3)(0x3098, 3, 0x3038)
    context = C.c_void_p(egl.eglCreateContext(display, None, None, attrs))
    if not context or not egl.eglMakeCurrent(display, None, None, context):
        raise RuntimeError(f"Cannot make GLES context current {egl.eglGetError():#x}")
    return display, context


def check_gl():
    error = gl.glGetError()
    if error:
        raise RuntimeError(f"GLES error {error:#x}")


def program(vertex, fragment):
    prog = gl.glCreateProgram()
    status, log = C.c_int(), C.create_string_buffer(8192)
    for stage, src in ((0x8B31, vertex), (0x8B30, fragment)):
        shader = gl.glCreateShader(stage)
        gl.glShaderSource(shader, 1, C.byref(C.c_char_p(src.encode())), None)
        gl.glCompileShader(shader)
        gl.glGetShaderiv(shader, 0x8B81, C.byref(status))
        if not status.value:
            gl.glGetShaderInfoLog(shader, len(log), None, log)
            raise RuntimeError(log.value.decode())
        gl.glAttachShader(prog, shader)
        gl.glDeleteShader(shader)
    gl.glLinkProgram(prog)
    gl.glGetProgramiv(prog, 0x8B82, C.byref(status))
    if not status.value:
        gl.glGetProgramInfoLog(prog, len(log), None, log)
        raise RuntimeError(log.value.decode())
    gl.glUseProgram(prog)
    return prog


def handle(generate):
    value = C.c_uint()
    generate(1, C.byref(value))
    return value.value


def texture(unit, internal, w, h, fmt, typ, pixels=None):
    name = handle(gl.glGenTextures)
    gl.glActiveTexture(0x84C0 + unit)
    gl.glBindTexture(TEXTURE, name)
    for key in (0x2801, 0x2800):  # min, mag
        gl.glTexParameteri(TEXTURE, key, 0x2600)  # nearest
    for key in (0x2802, 0x2803):
        gl.glTexParameteri(TEXTURE, key, 0x812F)  # clamp to edge
    ptr = None if pixels is None else C.c_void_p(pixels.ctypes.data)
    gl.glTexImage2D(TEXTURE, 0, internal, w, h, 0, fmt, typ, ptr)
    check_gl()
    return name


def source_and_surface():
    data = (D3.parent / "study.js").read_bytes()
    if hashlib.sha256(data).hexdigest() != "dc012aba3c399202cea1c1706d35805b472e32c019d2d6375c5d6524ef7972b4":
        raise ValueError("Study 01 source mismatch")
    js = data.decode()
    # Keep the terrain's design pitch at .40 even when changing the camera.
    surface_js = "const document={querySelector:()=>null};\n" + js.split("function render(){")[0]
    surface_js += """
const {top,tint}=makeSurface();
process.stdout.write(Buffer.from(top.buffer));
process.stdout.write(Buffer.from(tint.buffer));
"""
    raw = subprocess.check_output(["node", "-e", surface_js])
    n = WIDTH * HEIGHT
    top = np.frombuffer(raw, np.float32, n)
    tint = np.frombuffer(raw, np.uint8, offset=n*4).reshape(n, 4)
    return js, top, tint


def matrices(pitch, mirror):
    # Three's lookAt uses local +Z toward the eye. Negative up flips mirror X.
    sign = -1 if mirror else 1
    cs = math.sqrt(1 - pitch*pitch)
    eye = np.array([0, sign*5400*pitch - 110*mirror, 5400*cs])
    view = np.array([[sign, 0, 0, 0], [0, sign*cs, -pitch, 0],
                     [0, sign*pitch, cs, 0], [0, 0, 0, 1]], dtype=float)
    view[:3, 3] = -view[:3, :3] @ eye
    y, near, far = 5400/470.25, 2000, 9000
    proj = np.array([[y*9/16, 0, 0, 0], [0, y, 0, 0],
                     [0, 0, -(far+near)/(far-near), -2*near*far/(far-near)], [0, 0, -1, 0]])
    return eye, view, proj


def terrain(js, top, tint, pitch, mirror):
    # Reuse the actual probe clip, add only a second attachment for measurement.
    src = apply(js, 1.0)
    vert, frag = re.findall(r"(?:vertex|fragment)Shader:`([^`]+)`", src)[:2]
    header = """#version 300 es
precision highp float;
precision highp int;
uniform vec3 cameraPosition;
"""
    vertex = header + "#define varying out\nuniform mat4 viewMatrix,projectionMatrix;\n" + vert
    fragment = header + """#define varying in
layout(location=0) out vec4 color;
layout(location=1) out vec4 surface;
#define gl_FragColor color
""" + frag.replace("gl_FragColor=", "surface=vec4(cameraPosition-toEye,1.);gl_FragColor=")
    prog = program(vertex, fragment)

    def location(name):
        index = gl.glGetUniformLocation(prog, name.encode())
        if index < 0:
            raise ValueError(f"Missing uniform {name}")
        return index

    eye, view, projection = matrices(pitch, mirror)
    for name, mat in (("viewMatrix", view), ("projectionMatrix", projection)):
        packed = np.ascontiguousarray(mat.T, np.float32)
        gl.glUniformMatrix4fv(location(name), 1, 0, C.c_void_p(packed.ctypes.data))
    gl.glUniform3f(location("cameraPosition"), *map(C.c_float, eye))
    for name, value in (("cell", 1.13), ("start", -1700), ("clipBelow", -55 if mirror else -1e6)):
        gl.glUniform1f(location(name), C.c_float(value))
    texture(0, R32F, WIDTH, HEIGHT, RED, FLOAT, top)
    texture(1, RGBA8, WIDTH, HEIGHT, RGBA, U8, tint)
    gl.glUniform1i(location("elevation"), 0)
    gl.glUniform1i(location("mineral"), 1)
    # Three.PlaneGeometry's (a,b,d), (b,c,d) triangle order for a 128² cell tile.
    j, i = np.indices((128, 128), dtype=np.uint16)
    a = (129*j + i).ravel()
    indices = np.stack((a, a+129, a+1, a+129, a+130, a+1), axis=1)
    gl.glBindBuffer(0x8893, handle(gl.glGenBuffers))
    gl.glBufferData(0x8893, C.c_size_t(indices.nbytes), C.c_void_p(indices.ctypes.data), 0x88E4)
    check_gl()
    return indices.size


def pool_window(pitch):
    """Bounding box of the projected pool in bottom-left mirror target coordinates."""
    _, view, projection = matrices(pitch, True)
    corners = np.array([[x,-55,z,1] for x in (-700,-100) for z in (-620,-180)])
    clip = corners @ view.T @ projection.T
    pixels = (.5+.5*clip[:,:2]/clip[:,3:])*[3031,1704]
    low = np.floor(pixels.min(0)).astype(int)-2
    high = np.ceil(pixels.max(0)).astype(int)+2
    if np.any(low<0) or np.any(high>[3031,1704]):
        raise ValueError("Pool extends beyond the mirror")
    return tuple(map(int, (*low,*(high-low))))


def render(directory, pitch, scale, mirror, crop=False):
    if not 0 < pitch < 1 or not 0.01 <= scale <= 1:
        raise ValueError("Use pitch in (0,1) and scale in [0.01,1]")
    w, h = int(3031*scale), int(1704*scale)
    left = bottom = 0
    if crop:
        if not mirror or scale != 1:
            raise ValueError("Cropping requires a full-scale mirror")
        left,bottom,w,h = pool_window(pitch)
    js, top, tint = source_and_surface()
    display, context = init_gl()
    count = terrain(js, top, tint, pitch, mirror)
    gl.glBindFramebuffer(FRAMEBUFFER, handle(gl.glGenFramebuffers))
    for i, (internal, typ) in enumerate(((RGBA8, U8), (RGBA32F, FLOAT))):
        target = texture(2+i, internal, w, h, RGBA, typ)
        gl.glFramebufferTexture2D(FRAMEBUFFER, COLOR+i, TEXTURE, target, 0)
    gl.glDrawBuffers(2, (C.c_uint * 2)(COLOR, COLOR+1))
    rb = handle(gl.glGenRenderbuffers)
    gl.glBindRenderbuffer(0x8D41, rb)
    gl.glRenderbufferStorage(0x8D41, 0x81A6, w, h)  # depth24
    gl.glFramebufferRenderbuffer(FRAMEBUFFER, 0x8D00, 0x8D41, rb)
    if gl.glCheckFramebufferStatus(FRAMEBUFFER) != 0x8CD5:
        raise RuntimeError("Need RGBA32F and depth24 framebuffer support")
    gl.glViewport(-left, -bottom, int(3031*scale), int(1704*scale))
    gl.glEnable(0x0B71)  # depth test
    gl.glDepthFunc(0x0203)  # LEQUAL
    gl.glEnable(0x0B44)  # back-face culling
    # Keep 8-bit target quantization deterministic.
    gl.glDisable(0x0BD0)
    sky = [((n/255+.055)/1.055)**2.4 for n in (151, 164, 173)] if mirror else [0]*3
    clear = (C.c_float*4)(*sky, 1)
    samples = []
    instances = WIDTH*HEIGHT//(128*128)
    for _ in range(6):
        gl.glClearBufferfv(0x1800, 0, clear)
        gl.glClearBufferfv(0x1800, 1, (C.c_float*4)())
        gl.glClear(0x0100)
        gl.glFinish()
        start = perf_counter()
        gl.glDrawElementsInstanced(4, count, 0x1403, None, instances)
        gl.glFinish()
        samples.append(round((perf_counter()-start)*1000, 3))
        check_gl()
    directory.mkdir(parents=True, exist_ok=True)
    if not mirror:
        top.tofile(directory / "top.bin")
    for i, (name, dtype, typ) in enumerate((("color", np.uint8, U8), ("world", np.float32, FLOAT))):
        gl.glReadBuffer(COLOR+i)
        data = np.empty((h, w, 4), dtype=dtype)
        gl.glReadPixels(0, 0, w, h, RGBA, typ, C.c_void_p(data.ctypes.data))
        check_gl()
        if not np.isfinite(data).all() or not np.any(data):
            raise ValueError(f"Invalid attachment {name}")
        np.save(directory / name, data[::-1, :, :3] if i else data[::-1])
    report = dict(renderer=gl.glGetString(0x1F01).decode(), version=gl.glGetString(0x1F02).decode(),
                  width=w, height=h, left=left, bottom=bottom, pitch=pitch, mirror=mirror, scale=scale,
                  triangles=count*instances//3, warmup_ms=samples[0], ms=samples[1:],
                  measurement="terrain draw + glFinish, RGBA8 + diagnostic RGBA32F, depth24")
    egl.eglMakeCurrent(display, None, None, None)
    egl.eglDestroyContext(display, context)
    egl.eglTerminate(display)
    (directory / "timing.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("pitch", type=float)
    cli.add_argument("scale", type=float)
    cli.add_argument("mirror", type=int, choices=(0, 1))
    cli.add_argument("--crop", action="store_true")
    args = cli.parse_args()
    render(args.directory, args.pitch, args.scale, args.mirror, args.crop)
