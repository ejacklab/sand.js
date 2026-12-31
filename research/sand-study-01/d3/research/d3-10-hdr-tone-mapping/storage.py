"""Reuse the Study 02 recorder and draw path, with Mesa EGL for software replay."""
import ctypes as ct
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
D3 = HERE.parents[1]
sys.path[:0] = [str(D3), str(HERE.parent/"d3-02-pbr")]
import experiment
import replay
from modules.common import replace_once


def mesa():
    os.environ["EGL_PLATFORM"] = "surfaceless"
    egl = ct.CDLL("libEGL.so.1")
    gl = ct.CDLL("libGL.so.1")
    gl.glGetString.restype = ct.c_char_p
    egl.eglGetDisplay.restype = egl.eglCreateContext.restype = ct.c_void_p
    display = ct.c_void_p(egl.eglGetDisplay(None))
    if not egl.eglInitialize(display, None, None):
        raise RuntimeError("No surfaceless EGL")
    context = ct.c_void_p(egl.eglCreateContext(display, None, None, replay.ints(0x3098, 3, replay.END)))
    if not context or not egl.eglMakeCurrent(display, None, None, context):
        raise RuntimeError("ES3 context failed")
    return gl


from modules import d3_10_hdr, d3_08_glints
import models

FORMATS = {'byte':8, 'wide':8, 'capped':16, 'root':16, 'root32':32, 'linear':16, 'float':32}
TONE = 'c=c/(1.+c*vec3(.60,.72,.73));'


def source(effect):
    js = experiment.study()[0]
    if effect == 'plain':
        return js
    if effect == 'beck':
        return models.apply(js, 'beck15')
    if effect == 'glints':
        return d3_08_glints.apply(js, 1.)
    raise ValueError(effect)


def shaders(terrain, lens, name):
    if name in ('linear','float'):
        terrain = replace_once(terrain, 'sqrt(rgb*.45)', 'max(rgb,vec3(0.))')
        lens = replace_once(lens,'sum+=s*s;', 'sum+=s;')
        lens = replace_once(lens,'sum/(.45*float(samples))','sum/float(samples)')
    elif name == 'wide':
        terrain = replace_once(terrain, 'sqrt(rgb*.45)', 'sqrt(rgb*.1125)')
        lens = replace_once(lens, '.45*float(samples)', '.1125*float(samples)')
    elif name == 'capped':
        terrain = replace_once(terrain,'sqrt(rgb*.45)','min(sqrt(rgb*.45),vec3(1.))')
        depth = 'clamp((toEye.z-3500.)/3200.,0.,1.)'
        terrain = replace_once(terrain,depth,'floor(255.*'+depth+'+.5)/255.')
    if name not in ('byte','wide'):
        lens = replace_once(lens,'uniform sampler2D raw;', 'uniform highp sampler2D raw;')
    return terrain, lens


def allocate(engine, index, bits):
    gl = engine.gl
    frame, tex = engine.raw if index==0 else engine.output
    gl.glBindFramebuffer(replay.FRAME, frame)
    gl.glBindTexture(replay.TEXTURE, tex)
    gl.glTexImage2D(replay.TEXTURE,0,{8:0x8058,16:0x881A,32:0x8814}[bits],
                    *engine.sizes[index],0,replay.RGBA,0x1401 if bits==8 else 0x1406,None)
    replay.check(gl)
    if gl.glCheckFramebufferStatus(replay.FRAME)!=0x8CD5:
        raise RuntimeError('Incomplete float target')


def read(engine,index,bits):
    if bits==8:
        return engine.pixels(index).astype('f')/255
    w,h = engine.sizes[index]
    arr = np.empty((h,w,4),'f')
    gl = engine.gl
    gl.glReadPixels(0,0,w,h,replay.RGBA,0x1406,ct.c_void_p(arr.ctypes.data))
    replay.check(gl)
    if not np.isfinite(arr).all() or arr.min()<0:
        raise ValueError('Invalid radiance')
    return arr[::-1]


def timed(engine,program,index,count):
    times=[]
    for _ in range(count):
        start=perf_counter()
        engine.draw(program,index)
        times.append(round((perf_counter()-start)*1000,3))
    return times


def render(path, effect, names):
    original,page=experiment.study()
    src=source(effect)
    replay.study=lambda:(src,page.replace(original,src,1))
    replay.start=mesa
    engine=replay.Replay()
    a,b=engine.draws
    meta=dict(driver=engine.driver,scene=engine.scene_sha,focus=b['focus'],runs={})
    for name in names:
        frag, post=shaders(a['fragment'],b['fragment'],name)
        def program(draw, text):
            return replay.program(engine.gl, draw['vertex'],text)
        terrain=program(a,frag)
        lens=program(b,post)
        # Stop the exact same lens immediately before its display transform.
        meter=program(b,post.split(TONE)[0]+'gl_FragColor=vec4(c,rnd);}')
        bits=FORMATS[name]
        n=4 if effect=='plain' and name in ('byte','wide','linear','float') else 1
        allocate(engine,0,bits)
        terrain_ms=timed(engine,terrain,0,n)
        data=read(engine,0,bits)
        if name in ('byte','wide','capped','root','root32'):
            data[:,:,:3]**=2
            data[:,:,:3]/=.1125 if name=='wide' else .45
        np.save(path/(name+'-raw.npy'),data)
        allocate(engine,1,8)
        lens_ms=timed(engine,lens,1,n)
        def save(tag):
            Image.fromarray(engine.pixels(1)[:,:,:3]).save(path/(tag+'.png'),compress_level=1)
        save(name)
        if name=='linear' and effect=='plain':
            probe=d3_10_hdr.apply(src,1)
            line=next(s.strip() for s in probe.splitlines() if 'c=c/(1.+c*mix' in s)
            engine.draw(program(b,replace_once(post,TONE,line)),1)
            save('probe')
        allocate(engine,1,32)
        engine.draw(meter,1)
        np.save(path/(name+'-lens.npy'),read(engine,1,32))
        row=dict(terrain_ms=terrain_ms,lens_ms=lens_ms)
        if n>1:
            engine.sizes[1]=[1024,576]
            allocate(engine,1,8)
            row['half_size_lens_ms']=timed(engine,lens,1,4)
            engine.sizes[1]=[2048,1152]
        meta['runs'][name]=row
        print(effect,name,row,flush=True)
    (path/'stats.json').write_text(json.dumps(meta,indent=2))


if __name__=='__main__':
    render(Path(sys.argv[1]),sys.argv[2],sys.argv[3:])
