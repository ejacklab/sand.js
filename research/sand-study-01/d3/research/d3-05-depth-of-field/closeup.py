"""Reproject the D3-02 grain at five times image scale, using the actual terrain."""
import ctypes as C
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

import aperture
import build
from gpu import Lens, PREFIX, VERT
from terrain import gl, init_gl, program, check_gl, FRAMEBUFFER, RGBA, U8
from score import compare, Y, gradient
from trials import digest

ZOOM = 5.
CENTER = np.array([1557.5/2048,1-384.5/1152])


def projection(offset, focus):
    eye,view,p = aperture.subview(offset,focus)
    p[:2] *= ZOOM
    p[:2,2] += ZOOM*(2*CENTER-1)
    return eye,view,p


def run(folder, cache):
    folder.mkdir(parents=True,exist_ok=True)
    w = np.load(cache/"world.npy",mmap_mode="r")[int(384.5*1704/1152),int(1557.5*3031/2048)]
    focus = 5400-.4*float(w[1])-np.sqrt(.84)*float(w[2])
    image_mm = 36*ZOOM*5400/1672
    f = 1/(1/image_mm+1/(focus*.1))
    radius = f/(2*32*.1)
    init_gl()
    config = aperture.setup()
    pin = aperture.draw(config,*projection(np.zeros(2),focus))
    gl.glBindFramebuffer(FRAMEBUFFER,config[2])
    raw = np.empty((1704,3031,4),np.uint8)
    gl.glReadPixels(0,0,3031,1704,RGBA,U8,C.c_void_p(raw.ctypes.data))
    check_gl()
    sums = np.zeros((2,1152,2048,3),np.float32)
    for i,offset in enumerate(aperture.pupil(radius,32)):
        sums[i//16] += aperture.draw(config,*projection(offset,focus))
    ref = aperture.display(sums.sum(axis=0)/32)
    lens = Lens(raw[::-1].copy())
    script = build.make(lens.source,"disc",radius,52)
    frag = build.fragment(script)
    frag = build.replace_once(frag,"5400.*2048./1672.","5.*5400.*2048./1672.")
    frag = build.replace_once(frag,"(uv.y-.5)*940.5",f"({CENTER[1]-.5:.12f}+(uv.y-.5)/5.)*940.5")
    prog = program(VERT,PREFIX+frag)
    gl.glUniform1i(gl.glGetUniformLocation(prog,b"raw"),0)
    gl.glUniform1f(gl.glGetUniformLocation(prog,b"focus"),C.c_float(focus))
    gl.glUniform1f(gl.glGetUniformLocation(prog,b"pupil"),C.c_float(radius))
    gl.glUniform2f(gl.glGetUniformLocation(prog,b"picked"),C.c_float(-1),C.c_float(0))
    lens.draw()
    result = dict(focus=focus,magnification=image_mm/(focus*.1),focal_mm=f,
                  radius=radius,half_difference=compare(*aperture.display(sums/16)))
    for key,a in (("pinhole",aperture.display(pin)),("disc",lens.read()),("reference",ref)):
        y = a@Y
        path = folder/(key+".png")
        Image.fromarray(a).save(path)
        result[key]=dict(hash=digest(path),error=compare(a,ref),
                         grain_gradient=gradient(y[540:612,988:1060],np.ones((72,72),bool)),
                         foreground_gradient=gradient(y[960:1100,440:1600],np.ones((140,1160),bool)))
    (folder/"closeup.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
