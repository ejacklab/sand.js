"""Independent float64 ray integration and floating-point readback of the GLSL treatments."""
import ctypes as c
import json
from pathlib import Path
import sys

import numpy as np
from setup04 import HERE
from checks import save
import replay as es
from variants import CASES, MORE, code

# 0 to 10 km in five-metre increments. Slopes end 120 m below and 260 m above eye.
WIDTH = 2001
DIRECTIONS = np.array([[0,0,-1], [-.68,0,-.66], [.68,0,.66], [0,-.012,-1],
                       [0,.026,-1], [0,.000001,-1], [0,-.000001,-1]], dtype=float)
DIRECTIONS /= np.linalg.norm(DIRECTIONS,axis=1)[:,None]
LIGHT = np.array([-.68,.34,-.66])
LIGHT /= np.linalg.norm(LIGHT)
DARK = np.array([.08,.05,.025])
BRIGHT = np.array([.64,.41,.18])
VERTEX = """
void main(){
  vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
  gl_Position=vec4(2.*p-1.,0.,1.);
}
"""
FRAGMENT = """
uniform vec3 directions[7];
uniform vec3 patchColor;
void main(){
  float d = (gl_FragCoord.x-.5)*5.;
  vec3 V = -directions[int(gl_FragCoord.y)];
  vec3 toEye = V*d;
  vec3 L = normalize(vec3(-.68,.34,-.66));
  vec3 rgb = patchColor;
  // AIR
  gl_FragColor=vec4(rgb,1.);
}
"""


def reference(d, direction, count=128, eye=136., optical_range=15000.):
    """Solve the linear transport ODE by composite midpoint quadrature of its source.
    Independent of the shader's cell update. T to each sample uses an exact column.
    Lengths, direction y and phase cosine broadcast to a common shape.
    """
    mu = direction @ LIGHT
    source = np.array([.27,.305,.39])
    sun = np.array([2.65,1.85,1.12])
    dust = .944*(source+sun*((1-.75**2)/(4*np.pi*(1+.75**2-1.5*mu)**1.5))[...,None])
    gas = source+sun*(3*(1+mu*mu)/(16*np.pi))[...,None]
    gas0 = 13e-6*(550/np.array([650,550,450]))**4
    dust0 = np.log(20)/optical_range-13e-6
    beta = np.array([dust0,1.])*np.exp(-eye/np.array([180.,8000.]))
    u = d[...,None]*direction[...,1,None]/np.array([180.,8000.])

    def transmission(fraction):
        h = u*fraction
        avg = np.divide(-np.expm1(-h), h, out=np.ones_like(h), where=h!=0)
        integral = beta*avg*(d*fraction)[...,None]
        return np.exp(-integral[...,0,None]-gas0*integral[...,1,None])

    total = 0.
    for i in range(count):
        t = (i+.5)/count
        local = beta*np.exp(-u*t)
        total += transmission(t)*(local[...,0,None]*dust + local[...,1,None]*gas0*gas)
    return transmission(1.), total*(d/count)[...,None]


def grid(gl):
    gl.glBindFramebuffer(es.FRAME, es.object_id(gl.glGenFramebuffers))
    tex = es.object_id(gl.glGenTextures)
    gl.glBindTexture(es.TEXTURE, tex)
    gl.glTexStorage2D(es.TEXTURE, 1, 0x8814, WIDTH, len(DIRECTIONS))
    gl.glFramebufferTexture2D(es.FRAME, es.COLOR, es.TEXTURE,tex,0)
    if gl.glCheckFramebufferStatus(es.FRAME) != 0x8CD5:
        raise ValueError("Float target unavailable")
    gl.glViewport(0,0,WIDTH,len(DIRECTIONS))
    gl.glDisable(0x0BD0)


def samples(gl, body, step=5.):
    fragment = FRAGMENT.replace("*5.;", f"*{float(step)};")
    pid = es.program(gl, VERTEX, fragment.replace("// AIR",body))
    gl.glUseProgram(pid)
    vecs = DIRECTIONS.astype(np.float32)
    gl.glUniform3fv(gl.glGetUniformLocation(pid,b"directions"), len(vecs), es.POINTER(vecs.ctypes.data))
    outputs = []
    for p in (DARK, BRIGHT):
        gl.glUniform3fv(gl.glGetUniformLocation(pid,b"patchColor"), 1,(es.FLOAT*3)(*p))
        gl.glDrawArrays(4,0,3)
        value = np.empty((len(vecs),WIDTH,4),np.float32)
        gl.glReadPixels(0,0,WIDTH,len(vecs),es.RGBA,0x1406,es.POINTER(value.ctypes.data))
        es.check(gl)
        if not np.isfinite(value).all() or value.min()<0:
            raise ValueError("Invalid radiance")
        outputs.append(value[:,:,:3].astype(float))
    gl.glDeleteProgram(pid)
    return outputs


def display(rgb):
    return np.rint(255*(rgb/(1+rgb))**(1/2.2)).astype(int)


def measure(names):
    d = np.arange(WIDTH)[None,:]*5.
    dirs = DIRECTIONS[:,None,:]
    target, air = reference(d,dirs,256)
    coarse, other = reference(d,dirs,128)
    error = np.max(np.abs(air-other))
    if error > 1e-5:
        raise ValueError("Reference has not converged")
    gl = es.start()
    grid(gl)
    results = {}
    for name in names:
        dark, bright = samples(gl, code("dunes",name))
        transmission = (bright-dark)/(BRIGHT-DARK)
        if (np.max(np.abs(dark[:,0]-DARK))>1e-5 or np.max(np.diff(transmission,axis=1))>2e-6
                or transmission.min() < 0 or transmission.max()>1.000002):
            raise ValueError("Transmission guard failed for "+name)
        diff = np.stack([dark-(air+DARK*target),bright-(air+BRIGHT*target)])
        step = np.abs(np.diff(display(dark[0]),axis=0))
        cuts = np.flatnonzero(step.any(axis=1))+1
        longest = np.diff(np.r_[0,cuts,WIDTH]).max()
        r = dict(mae=np.abs(diff).mean(), max_error=np.abs(diff).max(),
                 mae_rgb=np.abs(diff).mean(axis=(0,1,2)).tolist(),
                 max_transmission_error=np.abs(target-transmission).max(),
                 horizontal_error=np.abs(diff[:,0]).mean(),
                 descent_error=np.abs(diff[:,3]).mean(), ascent_error=np.abs(diff[:,4]).mean(),
                 level_jump=np.max(np.abs(dark[5]-dark[6])),
                 step=int(step.max()), longest_flat=int(longest),
                 forward_3km=dark[1,600].tolist(), away_3km=dark[2,600].tolist(),
                 transmittance=transmission[0,[0,20,200,600,1200,2000]].tolist())
        results[name]=r
        print(name, r["mae"],r["max_error"], r["step"],r["longest_flat"])
    return dict(reference_delta=error, ranges=[0,100,1000,3000,6000,10000],
                directions=DIRECTIONS.tolist(), results=results)


if __name__ == "__main__":
    names = ("one",) if "--single" in sys.argv else CASES+MORE
    save(Path(sys.argv[1]),(json.dumps(measure(names),indent=2)+"\n").encode())
