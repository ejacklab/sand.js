"""Run one isolated water program, then the original Study 01 focus shader."""
import ctypes as C
from pathlib import Path
import re
from time import perf_counter

import numpy as np
from terrain import (gl, init_gl, program, texture, handle, check_gl, matrices, pool_window, D3,
                     FRAMEBUFFER, TEXTURE, RGBA, COLOR, RGBA8, RGBA32F, U8, FLOAT)

VERT = """#version 300 es
out vec2 coord;
void main(){
    coord=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(coord*2.-1.,0.,1.);
}"""
HEADER = """#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
out vec4 color;
"""
MODES = {
    "legacy-off": "LEGACY OFF", "legacy": "LEGACY", "wet": "OFF",
    "sky": "SKY", "mirror": "", "rough": "FILTER", "reference": "",
    "rough-reference": "FILTER", "narrow": "FILTER", "narrow-reference": "FILTER",
    "cropped": "WINDOW",
    "guarded": "FILTER GUARDED", "guarded-reference": "FILTER GUARDED"
}


def upload(unit, array, floating=False):
    h,w = array.shape[:2]
    data = np.ascontiguousarray(array[::-1])
    if floating:
        data = np.ascontiguousarray(np.pad(data, ((0,0),(0,0),(0,1))))
    tex = texture(unit, RGBA32F if floating else RGBA8, w,h,RGBA, FLOAT if floating else U8, data)
    if not floating:
        for key in (0x2800,0x2801):
            gl.glTexParameteri(TEXTURE,key,0x2601)
    return tex


def target(unit,w,h):
    fbo = handle(gl.glGenFramebuffers)
    gl.glBindFramebuffer(FRAMEBUFFER,fbo)
    tex = texture(unit,RGBA8,w,h,RGBA,U8)
    for key in (0x2800,0x2801):
        gl.glTexParameteri(TEXTURE,key,0x2601)
    gl.glFramebufferTexture2D(FRAMEBUFFER,COLOR,TEXTURE,tex,0)
    if gl.glCheckFramebufferStatus(FRAMEBUFFER) != 0x8CD5:
        raise RuntimeError("Incomplete output")
    return fbo,w,h


def measure(prog, frame):
    fbo,w,h = frame
    gl.glBindFramebuffer(FRAMEBUFFER,fbo)
    gl.glViewport(0,0,w,h)
    gl.glUseProgram(prog)
    times = []
    for _ in range(6):
        start = perf_counter()
        gl.glDrawArrays(4,0,3)
        gl.glFinish()
        times.append(round(1000*(perf_counter()-start),3))
        check_gl()
    data = np.empty((h,w,4),np.uint8)
    gl.glReadPixels(0,0,w,h,RGBA,U8,C.c_void_p(data.ctypes.data))
    check_gl()
    return data[::-1].copy(), times[1:]


def frames(state, pitch, names):
    init_gl()
    gl.glDisable(0x0BD0)
    for i, file in enumerate(("eye/color","eye/world","half/color","full/color")):
        upload(i,np.load(state/(file+".npy")),i==1)
    if "cropped" in names:
        upload(6,np.load(state/"window/color.npy"))
    raw = target(4,3031,1704)
    out = target(5,2048,1152)
    js = (D3.parent/"study.js").read_text()
    focus = re.findall(r"fragmentShader:`([^`]+)`",js)[-1]
    post = program(VERT,HEADER.replace("vec4 color","vec4 displayRGB")+"#define varying in\n#define gl_FragColor displayRGB\n#define texture2D texture\n"+focus)
    eye = matrices(pitch,False)[0]
    v = .352*940.5-470.25
    depth = v/(pitch+v*eye[2]/5400**2)
    gl.glUniform1f(gl.glGetUniformLocation(post,b"focus"),C.c_float((eye[2]-depth-3500)/3200))
    water = Path("water.glsl").read_text()
    for name in names:
        times = []
        buffer = None
        if name != "dry":
            full = name.endswith("reference")
            flags = MODES[name].split()
            defines = "".join(f"#define {key}\n" for key in flags)
            sigma = (1 if name.startswith(("narrow","guarded")) else 3)*(2 if full else 1)
            defines += f"#define SIGMA {sigma:.2f}\n#define RADIUS {int(3*sigma)}\n"
            prog = program(VERT,HEADER+defines+water)
            for key, unit in ((b"bed",0),(b"world",1),(b"reflection",3 if full else 2)):
                gl.glUniform1i(gl.glGetUniformLocation(prog,key),unit)
            if name=="cropped":
                gl.glUniform1i(gl.glGetUniformLocation(prog,b"reflection"),6)
                gl.glUniform2i(gl.glGetUniformLocation(prog,b"origin"),*pool_window(pitch)[:2])
            gl.glUniform3f(gl.glGetUniformLocation(prog,b"eye"),*map(C.c_float,eye))
            buffer,times = measure(prog,raw)
            gl.glDeleteProgram(prog)
        gl.glUseProgram(post)
        gl.glUniform1i(gl.glGetUniformLocation(post,b"raw"),0 if name=="dry" else 4)
        image,post_ms = measure(post,out)
        yield name, buffer, image[:,:,:3], dict(resolve_ms=times, focus_ms=post_ms)
