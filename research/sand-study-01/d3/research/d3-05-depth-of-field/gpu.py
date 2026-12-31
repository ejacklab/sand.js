"""Execute the exact built study lens fragment on an immutable RGBA8 texture."""
import ctypes as C
import math
from time import perf_counter

import numpy as np

import build
from terrain import (gl, init_gl, program, check_gl, FRAMEBUFFER, RGBA, U8, texture,
                     handle, COLOR, TEXTURE)
from resolve import VERT, HEADER, upload, target

PREFIX = (HEADER.replace("vec4 color","vec4 displayRGB")+
          "#define varying in\n#define gl_FragColor displayRGB\n#define texture2D texture\n")


class Lens:
    def __init__(self, raw, width=2048, height=1152):
        self.width, self.height = width,height
        self.source = build.study()[0]
        self.display, self.context = init_gl()
        gl.glDisable(0x0BD0)
        upload(0,raw)
        self.out = target(1,width,height)
        gl.glViewport(0,0,width,height)
        self.programs = {}
        self.shape = raw.shape[:2]
        self.setup_ms = None

    def prepare(self):
        h,w = self.shape
        prog = program(VERT,PREFIX+(build.HERE/"decode.glsl").read_text())
        gl.glUniform1i(gl.glGetUniformLocation(prog,b"sourceImage"),0)
        start = perf_counter()
        tex = texture(3,0x881A,w,h,RGBA,0x140B)  # RGBA16F, half float
        gl.glBindFramebuffer(FRAMEBUFFER,handle(gl.glGenFramebuffers))
        gl.glFramebufferTexture2D(FRAMEBUFFER,COLOR,TEXTURE,tex,0)
        if gl.glCheckFramebufferStatus(FRAMEBUFFER)!=0x8CD5:
            raise ValueError("Float target unavailable")
        gl.glViewport(0,0,w,h)
        gl.glDrawArrays(4,0,3)
        gl.glBindFramebuffer(FRAMEBUFFER,self.out[0])
        gl.glGenerateMipmap(TEXTURE)
        gl.glTexParameteri(TEXTURE,0x2801,0x2703)
        gl.glTexParameteri(TEXTURE,0x2800,0x2601)
        gl.glFinish()
        check_gl()
        self.setup_ms = (perf_counter()-start)*1000
        gl.glViewport(0,0,self.width,self.height)

    def use(self, mode, row, radius, taps=32, picked=None, diagnostic=False):
        if mode in ("linear","pyramid","guard","selective","closest","mixed","filtered","bounded_filter","combined_filter") and self.setup_ms is None:
            self.prepare()
        key = mode,radius,taps,diagnostic
        if key not in self.programs:
            script = build.make(self.source,mode,radius,taps)
            frag = build.fragment(script)
            if diagnostic:
                frag = frag[:frag.index("        c=c/(1.+c*")]+"gl_FragColor=vec4(c*.45,1.);}"
            self.programs[key] = program(VERT,PREFIX+frag)
        prog = self.programs[key]
        gl.glUseProgram(prog)
        loc = lambda name: gl.glGetUniformLocation(prog,name.encode())
        focus = build.plane(row)
        if mode in ("original","prototype"):
            focus = (5400*math.sqrt(.84)-build.distance(row)-3500)/3200
        gl.glUniform1i(loc("raw"),0)
        gl.glUniform1i(loc("linearCache"),3)
        gl.glUniform1f(loc("focus"),C.c_float(focus))
        gl.glUniform1f(loc("pupil"),C.c_float(radius))
        gl.glUniform2f(loc("picked"),*map(C.c_float,picked or (-1,0)))
        check_gl()

    def draw(self):
        start = perf_counter()
        gl.glDrawArrays(4,0,3)
        gl.glFinish()
        check_gl()
        return round(1000*(perf_counter()-start),3)

    def read(self):
        a = np.empty((self.height,self.width,4),np.uint8)
        gl.glReadPixels(0,0,self.width,self.height,RGBA,U8,C.c_void_p(a.ctypes.data))
        check_gl()
        return a[::-1,:,:3].copy()
