"""Draw the metre-scale indexed bed through the same ANGLE context as Study 01."""
import ctypes as c
import numpy as np

from setup04 import HERE
import replay as es
from capture import sha

W, H = 1536, 864
VERT = (HERE/"dune.vert").read_text()
FRAG = (HERE/"dune.frag").read_text()
OUTPUT = "gl_FragColor=vec4(pow(rgb/(1.+rgb),vec3(1./2.2)),1.);"


class Dunes:
    def __init__(self, terrain):
        self.gl = gl = es.start()
        self.driver = [gl.glGetString(key).decode() for key in (0x1F01, 0x1F02)]
        self.scene_sha = sha(terrain)
        n, m = map(int, np.frombuffer(terrain, "<u4", 2))
        if len(terrain) != 8+4*(n+m+n//3*2) or n % 3:
            raise ValueError("Invalid terrain")
        self.count = m
        gl.glBindVertexArray(es.object_id(gl.glGenVertexArrays))
        end = 8+4*(n+n//3*2)
        for target, data in [(0x8892, terrain[8:end]), (0x8893, terrain[end:])]:
            gl.glBindBuffer(target, es.object_id(gl.glGenBuffers))
            gl.glBufferData(target, len(data), data, 0x88E4)
        gl.glVertexAttribPointer(0, 3, 0x1406, 0, 0, None)
        gl.glEnableVertexAttribArray(0)
        gl.glVertexAttribPointer(1, 2, 0x1406, 0, 0, es.POINTER(4*n))
        gl.glEnableVertexAttribArray(1)
        self.fbo, _ = es.target(gl, (W,H), True)
        self.debug, _ = es.target(gl, (W,H), True)
        t = es.object_id(gl.glGenTextures)
        gl.glBindTexture(es.TEXTURE, t)
        gl.glTexStorage2D(es.TEXTURE, 1, 0x8814, W, H)
        gl.glFramebufferTexture2D(es.FRAME, es.COLOR, es.TEXTURE, t, 0)
        if gl.glCheckFramebufferStatus(es.FRAME) != 0x8CD5:
            raise ValueError("Need float color attachment")
        gl.glViewport(0, 0, W, H)
        gl.glEnable(0x0B71)
        gl.glDepthFunc(0x0203)
        gl.glEnable(0x0B44)
        gl.glDisable(0x0BD0)
        es.check(gl)

    def draw(self, pid, debug=False):
        gl = self.gl
        gl.glBindFramebuffer(es.FRAME, self.debug if debug else self.fbo)
        gl.glUseProgram(pid)
        gl.glClear(0x4100)
        gl.glDrawElements(4, self.count, 0x1405, None)
        gl.glFinish()
        es.check(gl)

    def capture(self, fragment, debug=False):
        if debug:
            fragment = fragment.replace(OUTPUT, "gl_FragColor=vec4(rgb,length(toEye));")
        gl = self.gl
        pid = es.program(gl, VERT, fragment)
        self.draw(pid, debug)
        result = np.empty((H,W,4), np.float32 if debug else np.uint8)
        gl.glReadPixels(0,0,W,H,es.RGBA,0x1406 if debug else es.BYTE,es.POINTER(result.ctypes.data))
        es.check(gl)
        gl.glDeleteProgram(pid)
        return result[::-1].copy()
