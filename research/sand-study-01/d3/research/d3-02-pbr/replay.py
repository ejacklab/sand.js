"""Two-draw GLES 3 replay of hash-checked Study 01 on Chrome's headless ANGLE.
Run from this directory with PYTHONPATH containing ../.. . No browser required.
"""
import ctypes as c
import json
import os
from pathlib import Path
import subprocess

import numpy as np
from capture import sha
from experiment import study

HERE = Path(__file__).resolve().parent
ANGLE = Path(os.environ.get("ANGLE", "/opt/google/chrome"))
POINTER = c.c_void_p
FLOAT = c.c_float
END = 0x3038
TEXTURE, RGBA, BYTE = 0x0DE1, 0x1908, 0x1401
FRAME, DEPTH, COLOR = 0x8D40, 0x8D00, 0x8CE0


def ints(*values):
    return (c.c_int * len(values))(*values)


def start():
    egl = c.CDLL(str(ANGLE / "libEGL.so"))
    gl = c.CDLL(str(ANGLE / "libGLESv2.so"))
    for fn in [egl.eglGetPlatformDisplay, egl.eglCreateContext, egl.eglCreatePbufferSurface]:
        fn.restype = POINTER
    # EGL_ANGLE_platform_angle, Vulkan, SwiftShader, surfaceless native platform.
    attrs = (c.c_ssize_t * 7)(0x3203, 0x3450, 0x3209, 0x3487, 0x348F, 0x31DD, END)
    display = POINTER(egl.eglGetPlatformDisplay(0x3202, None, attrs))
    config, count = POINTER(), c.c_int()
    spec = ints(0x3033, 1, 0x3040, 0x40, 0x3024, 8, 0x3023, 8, 0x3022, 8, 0x3021, 8, END)
    if not (display and egl.eglInitialize(display, None, None)
            and egl.eglChooseConfig(display, spec, c.byref(config), 1, c.byref(count)) and count.value):
        raise RuntimeError(f"EGL config {egl.eglGetError():x}")
    ctx = POINTER(egl.eglCreateContext(display, config, None, ints(0x3098, 3, END)))
    surf = POINTER(egl.eglCreatePbufferSurface(display, config, ints(0x3057, 1, 0x3056, 1, END)))
    if not (ctx and surf and egl.eglMakeCurrent(display, surf, surf, ctx)):
        raise RuntimeError(f"EGL context {egl.eglGetError():x}")
    gl.glGetString.restype = c.c_char_p
    return gl


def object_id(create):
    value = c.c_uint()
    create(1, c.byref(value))
    return value.value


def program(gl, vertex, fragment):
    pid = gl.glCreateProgram()
    header = "#version 300 es\nprecision highp float;\nprecision highp int;\n"
    vs = """#define varying out
        uniform mat4 projectionMatrix, viewMatrix;
        uniform vec3 cameraPosition;
        layout(location=0) in vec3 position;
        layout(location=1) in vec2 uv;
    """
    fs = """#define varying in
        #define texture2D texture
        layout(location=0) out highp vec4 outputColor;
        #define gl_FragColor outputColor
    """
    ok = c.c_int()
    log = c.create_string_buffer(8192)
    for kind, source in [(0x8B31, vs+vertex), (0x8B30, fs+fragment)]:
        shader = gl.glCreateShader(kind)
        gl.glShaderSource(shader, 1, c.byref(c.c_char_p((header+source).encode())), None)
        gl.glCompileShader(shader)
        gl.glGetShaderiv(shader, 0x8B81, c.byref(ok))
        if not ok.value:
            gl.glGetShaderInfoLog(shader, len(log), None, log)
            raise ValueError(log.value.decode())
        gl.glAttachShader(pid, shader)
        gl.glDeleteShader(shader)
    gl.glLinkProgram(pid)
    gl.glGetProgramiv(pid, 0x8B82, c.byref(ok))
    if not ok.value:
        gl.glGetProgramInfoLog(pid, len(log), None, log)
        raise ValueError(log.value.decode())
    return pid


def texture(gl, width, height, data=None, heightfield=False, linear=False):
    tex = object_id(gl.glGenTextures)
    gl.glBindTexture(TEXTURE, tex)
    for mode in [0x2800, 0x2801]:
        gl.glTexParameteri(TEXTURE, mode, 0x2601 if linear else 0x2600)
    for wrap in [0x2802, 0x2803]:
        gl.glTexParameteri(TEXTURE, wrap, 0x812F)
    internal, fmt, dtype = (0x822E, 0x1903, 0x1406) if heightfield else (0x8058, RGBA, BYTE)
    gl.glTexImage2D(TEXTURE, 0, internal, width, height, 0, fmt, dtype, data)
    return tex


def target(gl, size, depth):
    frame = object_id(gl.glGenFramebuffers)
    gl.glBindFramebuffer(FRAME, frame)
    tex = texture(gl, *size, linear=True)
    gl.glFramebufferTexture2D(FRAME, COLOR, TEXTURE, tex, 0)
    if depth:
        rb = object_id(gl.glGenRenderbuffers)
        gl.glBindRenderbuffer(0x8D41, rb)
        gl.glRenderbufferStorage(0x8D41, 0x81A6, *size)
        gl.glFramebufferRenderbuffer(FRAME, DEPTH, 0x8D41, rb)
    if gl.glCheckFramebufferStatus(FRAME) != 0x8CD5:
        raise RuntimeError("Incomplete framebuffer")
    return frame, tex


def check(gl):
    error = gl.glGetError()
    if error:
        raise RuntimeError(f"GLES error {error:x}")


class Replay:
    """One context per process. Keep the common geometry and textures resident."""
    def __init__(self):
        self.source, page = study()
        data = subprocess.check_output(["node", HERE/"scene.cjs"], input=page.encode())
        header, blobs = data.split(b"\n", 1)
        scene = json.loads(header)
        self.draws = scene["draws"]
        self.sizes = [scene["target"], scene["size"]]
        self.scene_sha = sha(data)
        gl = self.gl = start()
        self.driver = [gl.glGetString(key).decode() for key in (0x1F01, 0x1F02)]
        self.raw, self.output = [target(gl, size, i == 0) for i, size in enumerate(self.sizes)]
        gl.glBindTexture(TEXTURE, 0)
        self.vaos = []
        offset = 0

        def read(desc, expected):
            nonlocal offset
            if desc["type"] != expected:
                raise ValueError("Study attribute format changed")
            offset += desc["bytes"]
            return blobs[offset-desc["bytes"]:offset]

        for i, draw in enumerate(self.draws):
            vao = object_id(gl.glGenVertexArrays)
            self.vaos.append(vao)
            gl.glBindVertexArray(vao)
            gl.glBindBuffer(0x8893, object_id(gl.glGenBuffers))
            indices = read(draw["index"], "Uint16Array")
            gl.glBufferData(0x8893, len(indices), indices, 0x88E4)
            if i == 0:
                self.maps = []
                for name, dtype in [("elevation", "Float32Array"), ("mineral", "Uint8Array")]:
                    a = draw[name]
                    self.maps.append(texture(gl, a["width"], a["height"], read(a, dtype), name == "elevation"))
            else:
                for slot, name in enumerate(["position", "uv"]):
                    values = read(draw[name], "Float32Array")
                    gl.glBindBuffer(0x8892, object_id(gl.glGenBuffers))
                    gl.glBufferData(0x8892, len(values), values, 0x88E4)
                    gl.glVertexAttribPointer(slot, 3-slot, 0x1406, 0, 0, None)
                    gl.glEnableVertexAttribArray(slot)
        triangles = [d["instances"] * d["index"]["bytes"] // 6 for d in self.draws]
        if (offset != len(blobs) or triangles != [11796480, 2]
                or self.sizes != [[3031, 1704], [2048, 1152]]):
            raise ValueError("Study geometry or size changed")
        gl.glEnable(0x0B44)  # Cull back faces
        gl.glDepthFunc(0x0203)
        gl.glClearColor(FLOAT(0), FLOAT(0), FLOAT(0), FLOAT(1))
        self.focus = program(gl, self.draws[1]["vertex"], self.draws[1]["fragment"])
        check(gl)

    def compile(self, script):
        terrain = self.draws[0]
        before, after = self.source.split(terrain["fragment"])
        if not script.startswith(before) or not script.endswith(after):
            raise ValueError("Change outside terrain fragment shader")
        return program(self.gl, terrain["vertex"], script[len(before):-len(after)])

    def draw(self, pid, i=0):
        gl, d = self.gl, self.draws[i]

        def loc(name):
            return gl.glGetUniformLocation(pid, name.encode())

        gl.glBindFramebuffer(FRAME, [self.raw, self.output][i][0])
        gl.glViewport(0, 0, *self.sizes[i])
        gl.glUseProgram(pid)
        gl.glBindVertexArray(self.vaos[i])
        if i == 0:
            gl.glEnable(0x0B71)
            for key in ["view", "projection"]:
                gl.glUniformMatrix4fv(loc(key+"Matrix"), 1, 0, (FLOAT*16)(*d[key]))
            gl.glUniform3fv(loc("cameraPosition"), 1, (FLOAT*3)(*d["eye"]))
            for key in ["cell", "start"]:
                gl.glUniform1f(loc(key), FLOAT(d[key]))
            textures = zip(["elevation", "mineral"], self.maps)
        else:
            gl.glDisable(0x0B71)
            gl.glUniform1f(loc("focus"), FLOAT(d["focus"]))
            textures = [("raw", self.raw[1])]
        for unit, (name, tex) in enumerate(textures):
            gl.glActiveTexture(0x84C0+unit)
            gl.glBindTexture(TEXTURE, tex)
            gl.glUniform1i(loc(name), unit)
        gl.glClear(0x4000 | 0x0100)
        gl.glDrawElementsInstanced(4, d["index"]["bytes"]//2, 0x1403, None, d["instances"])
        gl.glFinish()
        check(gl)

    def pixels(self, i):
        w, h = self.sizes[i]
        values = np.empty((h, w, 4), dtype=np.uint8)
        self.gl.glReadPixels(0, 0, w, h, RGBA, BYTE, POINTER(values.ctypes.data))
        check(self.gl)
        return values[::-1]

    def capture(self, pid):
        self.draw(pid)
        raw = self.pixels(0)
        self.draw(self.focus, 1)
        return raw, self.pixels(1)[:, :, :3]


if __name__ == "__main__":
    import sys
    from PIL import Image
    replay = Replay()
    raw, rgb = replay.capture(replay.compile(sys.stdin.read()))
    ceiling = raw[:, :, :3] == 255
    result = dict(scene=replay.scene_sha, driver=replay.driver,
                  raw_ceiling=ceiling.sum(axis=(0, 1)).tolist(),
                  raw_any=int(ceiling.any(axis=2).sum()), rgb_sha=sha(rgb.tobytes()))
    print(json.dumps(result), flush=True)
    Image.fromarray(rgb).save(sys.stdout.buffer, format="PNG")
