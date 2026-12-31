"""Challenge the legacy replay with D3-03's literal depth-tested plane at .40."""
import ctypes as C
import json
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image

from terrain import (apply, gl, init_gl, check_gl, program, source_and_surface,
                     terrain, matrices, handle, FRAMEBUFFER, FLOAT)
from resolve import target, upload, measure, HEADER, VERT


def uniforms(prog, name):
    location = gl.glGetUniformLocation(prog, name.encode())
    if location < 0:
        raise ValueError(f"Missing {name}")
    return location


def validate(state):
    js,top,tint = source_and_surface()
    init_gl()
    count = terrain(js,top,tint,.4,False)
    draw = target(2,3031,1704)
    rb = handle(gl.glGenRenderbuffers)
    gl.glBindRenderbuffer(0x8D41,rb)
    gl.glRenderbufferStorage(0x8D41,0x81A6,3031,1704)
    gl.glFramebufferRenderbuffer(FRAMEBUFFER,0x8D00,0x8D41,rb)
    gl.glViewport(0,0,3031,1704)
    gl.glEnable(0x0B71)
    gl.glDepthFunc(0x0203)
    gl.glEnable(0x0B44)
    gl.glDisable(0x0BD0)
    gl.glClear(0x4100)
    gl.glDrawElementsInstanced(4,count,0x1403,None,360)
    check_gl()
    upload(3,np.load(state/"half/color.npy"))
    _,_,vs,fs,_,post = re.findall(r"(?:vertex|fragment)Shader:`([^`]+)`",apply(js,1.))
    plane = program("""#version 300 es
#define varying out
layout(location=0) in vec3 position;
uniform mat4 modelMatrix,viewMatrix,projectionMatrix;
uniform vec3 cameraPosition;
"""+vs,HEADER+"#define varying in\n#define texture2D texture\n#define gl_FragColor color\n"+fs)
    vertices = np.array([[-300,220,0],[-300,-220,0],[300,220,0],
                         [-300,-220,0],[300,-220,0],[300,220,0]],np.float32)
    gl.glBindBuffer(0x8892,handle(gl.glGenBuffers))
    gl.glBufferData(0x8892,C.c_size_t(vertices.nbytes),C.c_void_p(vertices.ctypes.data),0x88E4)
    gl.glEnableVertexAttribArray(0)
    gl.glVertexAttribPointer(0,3,FLOAT,0,0,None)
    eye,view,proj = matrices(.4,False)
    _,mirror,_ = matrices(.4,True)
    model = np.array([[1,0,0,-400],[0,0,1,-55],[0,-1,0,-400],[0,0,0,1]])
    for key,matrix in (("modelMatrix",model),("projectionMatrix",proj),
                       ("viewMatrix",view),("mirrorVP",proj@mirror)):
        data = np.ascontiguousarray(matrix.T,dtype=np.float32)
        gl.glUniformMatrix4fv(uniforms(plane,key),1,0,C.c_void_p(data.ctypes.data))
    gl.glUniform3f(uniforms(plane,"cameraPosition"),*map(C.c_float,eye))
    gl.glUniform1i(uniforms(plane,"reflected"),3)
    out = target(4,2048,1152)
    lens = program(VERT,HEADER.replace("vec4 color","vec4 displayRGB")+
                   "#define varying in\n#define texture2D texture\n#define gl_FragColor displayRGB\n"+post)
    v = .352*940.5-470.25
    z = v/(.4+v*eye[2]/5400**2)
    gl.glUniform1f(uniforms(lens,"focus"),C.c_float((eye[2]-z-3500)/3200))
    gl.glUniform1i(uniforms(lens,"raw"),2)
    results = {}
    for strength,name in enumerate(("legacy-off","legacy")):
        gl.glEnable(0x0B71)
        gl.glUseProgram(plane)
        gl.glBindFramebuffer(FRAMEBUFFER,draw[0])
        gl.glViewport(0,0,3031,1704)
        gl.glUniform1f(uniforms(plane,"strength"),C.c_float(strength))
        gl.glDrawArrays(4,0,6)
        check_gl()
        gl.glDisable(0x0B71)
        pixels,_ = measure(lens,out)
        image = pixels[:,:,:3]
        Image.fromarray(image).save(state/(name+"-direct.png"))
        delta = abs(np.asarray(Image.open(state/name/"frame.png")).astype(int)-image)
        results[name] = dict(mae=float(delta.mean()),max=int(delta.max()),
                             changed=int(np.any(delta,axis=2).sum()))
    return results


if __name__=="__main__":
    print(json.dumps(validate(Path(sys.argv[1]))))
