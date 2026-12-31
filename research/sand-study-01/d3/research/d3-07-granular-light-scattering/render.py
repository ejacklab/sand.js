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


import hashlib
import subprocess
import resource
from modules import (d3_06_grain_geometry, d3_07_granular_scattering, d3_08_glints,
                     d3_09_occlusion, d3_11_skylight)
import models

PAIRS = dict(geometry=d3_06_grain_geometry, glints=d3_08_glints,
             ao=d3_09_occlusion, sky=d3_11_skylight)


def source_for(effect):
    source = experiment.study()[0]
    if effect == 'pbr':
        return models.apply(source, 'beck15')
    return PAIRS[effect].apply(source, 1.) if effect else source


def script_for(name):
    mode, _, effect = name.partition('-')
    source = source_for(effect)
    return d3_07_granular_scattering.apply(source,1) if mode == 'probe' else source


def kernel():
    sparse = (HERE/'transport.js').read_text()
    return (HERE/'dense.js').read_text()+replace_once(sparse,'function transport(', 'function sparse(')


def bake(source, mode, scale=1):
    js = source.split('function render(){')[0]
    js = replace_once(js, 'function grain(', 'const owner=new Uint32Array(W*H);let id=0;function grain(')
    js = replace_once(js, 'const orig=bed', 'id++;const orig=bed')
    js = replace_once(js, 'if(h>top[p]){', 'if(h>top[p]){owner[p]=id;')
    js = replace_once(js, 'W*H*.175', f'W*H*.175*{scale}')
    js = replace_once(js, 'return {top,tint};', 'return {top,tint,owner};')
    js = 'const document={querySelector:()=>null};\n'+js+kernel()
    js += """
const t=performance.now(),{top,tint,owner}=makeSurface(),u=performance.now();
const data=transport(W,H,step,top,tint,owner,'MODE','dry');
const end=performance.now();
const digest=a=>require('node:crypto').createHash('sha256').update(a).digest('hex');
console.error(JSON.stringify({generation_ms:u-t,bake_ms:end-u,
  peak_KiB:process.resourceUsage().maxRSS,top:digest(top),tint:digest(tint),map:digest(data)}));
process.stdout.write(Buffer.from(data.buffer));
""".replace('MODE', mode)
    res = subprocess.run(['node','-'], input=js.encode(), stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE)
    if res.returncode:
        raise RuntimeError(res.stderr.decode())
    data = np.frombuffer(res.stdout, np.float32).reshape(2560,2304,4)
    assert np.isfinite(data).all() and data.min() >= 0 and data[:,:,3].max() <= 1
    return data, json.loads(res.stderr)


def shader(vs, fs):
    both = 'varying highp vec4 transfer;\n'
    vs = both + 'uniform highp sampler2D flux;\n' + replace_once(
        vs, 'toEye=cameraPosition-pos;', 'transfer=texelFetch(flux,p,0);toEye=cameraPosition-pos;')
    fs = both + 'uniform highp float amount;\n' + replace_once(
        fs, 'gl_FragColor=vec4(sqrt(rgb*.45),', '''
        rgb+=amount*(transfer.rgb-transfer.a*base*sun*sunlit*ao);
        gl_FragColor=vec4(sqrt(rgb*.45),''')
    return vs, fs


def run(path, name):
    mode, _, effect = name.partition('-')
    script = script_for(name)
    original, page = experiment.study()
    replay.study = lambda: (script, page.replace(original, script, 1))
    replay.start = mesa
    engine = replay.Replay()
    d, lens = engine.draws
    gl = engine.gl
    meta = dict(driver=engine.driver,scene=engine.scene_sha,frames={})
    eye = np.array(d['eye'])
    vs, fs = d['vertex'], d['fragment']
    extra = mode not in ('off','probe')
    if extra:
        data, meta['bake'] = bake(script,mode)
        vs,fs = shader(vs,fs)
        gl.glActiveTexture(0x84C2)
        tex = replay.object_id(gl.glGenTextures)
        gl.glBindTexture(replay.TEXTURE,tex)
        for param in (0x2800,0x2801):
            gl.glTexParameteri(replay.TEXTURE,param,0x2600)
        gl.glTexImage2D(replay.TEXTURE,0,0x8814,2304,2560,0,replay.RGBA,0x1406,
                        ct.c_void_p(data.ctypes.data))
        replay.check(gl)
    for view,dist in [('study',5400),('near',1100),('mid',5400),('far',10800)]:
        if effect and view!='study':
            break
        fragment = fs
        if view!='study':
            d['eye'] = (eye*dist/5400).tolist()
            d['view'][14] = -dist
            d['projection'][10] = -18100/17900
            d['projection'][14] = -3600000/17900
            dz = d['eye'][2]-eye[2]
            fragment = replace_once(fs,'toEye.z-3500.',f'toEye.z-({dz:.10f})-3500.')
            lens['focus'] = float((eye[2]-3500)/3200)
        for amount in ([1.] if effect or mode=='off' else [1.,.5]):
            tag = view + ('50' if amount==.5 else '')
            code = fragment
            if mode=='probe' and amount==.5:
                code = replace_once(code,'*.16*1.0;', '*.16*0.5;')
            pid = replay.program(gl,vs,code)
            if extra:
                gl.glUseProgram(pid)
                gl.glUniform1i(gl.glGetUniformLocation(pid,b'flux'),2)
                gl.glUniform1f(gl.glGetUniformLocation(pid,b'amount'),ct.c_float(amount))
            times=[]
            for i in range(3 if tag=='study' and not effect else 1):
                t=perf_counter()
                engine.draw(pid)
                u=perf_counter()
                engine.draw(engine.focus,1)
                times.append([round(1000*(u-t),2),round(1000*(perf_counter()-u),2)])
            rgb = engine.pixels(1)[:,:,:3]
            assert rgb[396:756,664:1384].max(axis=2).min()>0
            Image.fromarray(rgb).save(path/(tag+'.png'),compress_level=1)
            gl.glBindFramebuffer(replay.FRAME, engine.raw[0])
            clipped=int((engine.pixels(0)[:,:,:3]==255).any(axis=2).sum())
            meta['frames'][tag]=dict(draw_ms=times,raw_clip=clipped,
                                     rgb=hashlib.sha256(rgb.tobytes()).hexdigest())
    (path/'stats.json').write_text(json.dumps(meta))


if __name__=='__main__':
    run(Path(sys.argv[1]),sys.argv[2])
