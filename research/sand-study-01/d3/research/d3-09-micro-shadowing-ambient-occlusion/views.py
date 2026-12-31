"""Replay the cached maps from three distances, checking central native terrain pixels."""
import ctypes as C
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image
import build
from capture import sha
from terrain import gl, check_gl, terrain, init_gl, matrices, handle, FRAMEBUFFER, RGBA, U8, source_and_surface
from resolve import target
from measure import Y,load,write,plate

CROPS = ('original','probe','slopes','horizon','rays','lattice','graded')


def views(root,out):
    js,top,base = source_and_surface()
    init_gl()
    index = load(root/'all.json')
    results = {}
    rows = []
    for name in CROPS:
        path = root/index[name]
        record = load(path/'draw.json')
        if record['top']!=sha(top.tobytes()) or record['sun']!=sha(base[:,3].tobytes()):
            raise ValueError('Geometry or sun mismatch')
        tint = base.copy()
        tint[:,2] = np.array(Image.open(path/'map.png')).ravel()
        count = terrain((path/'study.js').read_text(),top,tint,.4,False)
        current = C.c_int()
        gl.glGetIntegerv(0x8B8D,C.byref(current))
        if not rows:
            target(2,256,144)
            rb = handle(gl.glGenRenderbuffers)
            gl.glBindRenderbuffer(0x8D41,rb)
            gl.glRenderbufferStorage(0x8D41,0x81A6,256,144)
            gl.glFramebufferRenderbuffer(FRAMEBUFFER,0x8D00,0x8D41,rb)
            gl.glEnable(0x0B71)
            gl.glDepthFunc(0x0203)
            gl.glEnable(0x0B44)
            gl.glDisable(0x0BD0)
        panels = []
        entry = {}
        for factor in (.75,1.,1.4):
            eye,view,_ = matrices(.4,False)
            eye *= factor
            view[:3,3] = -view[:3,:3]@eye
            packed = np.ascontiguousarray(view.T,np.float32)
            gl.glUniformMatrix4fv(gl.glGetUniformLocation(current,b'viewMatrix'),1,0,C.c_void_p(packed.ctypes.data))
            gl.glUniform3f(gl.glGetUniformLocation(current,b'cameraPosition'),*map(C.c_float,eye))
            gl.glViewport(-1388,-780,3031,1704)
            gl.glClear(0x4100)
            gl.glDrawElementsInstanced(4,count,0x1403,None,360)
            data = np.empty((144,256,4),np.uint8)
            gl.glReadPixels(0,0,256,144,RGBA,U8,C.c_void_p(data.ctypes.data))
            check_gl()
            # Apply the original display transform without interpolation, lens or dither.
            rgb = (data[::-1,:,:3]/255)**2/.45
            display = np.rint(255*(rgb/(1+rgb*[.60,.72,.73]))**(1/2.2)).clip(0,255).astype(np.uint8)
            luma = display@Y
            detail = sum(abs(np.diff(luma,axis=a)).mean() for a in (0,1))/2
            entry[str(factor)] = dict(mean=luma.mean(),detail=detail,relative=detail/luma.mean(),
                                      pixels=sha(data[:,:,:3].tobytes()))
            panels.append(Image.fromarray(display))
        rows.append((name,panels))
        results[name] = entry
    write(out/'views.json',results)
    plate(out/'views.webp','Study 01    /    Move the eye along its axis',
          'Same central terrain    ·    native 256 × 144 crops    ·    before lens filtering',
          ['Near 4050','Original 5400','Far 7560'],rows)


if __name__=='__main__':
    views(*map(Path,sys.argv[1:]))
