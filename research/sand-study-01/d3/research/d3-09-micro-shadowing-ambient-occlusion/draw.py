"""GLES replay of the generated dry study. Resolve once without blur and once with it."""
import ctypes as C
import json
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter

import numpy as np
from PIL import Image
import build
from terrain import gl, check_gl, program, terrain, init_gl, matrices, handle, FRAMEBUFFER
from resolve import target, measure, VERT, HEADER
from capture import sha


def surface(js,folder):
    code = 'const document={querySelector:()=>null};\n'+js.split('function render(){')[0]
    code = code.replace('  // A pair of horizons', '  const sunStart=performance.now();\n  // A pair of horizons')
    code = code.replace(build.MARK,'  const valleyStart=performance.now();\n'+build.MARK)
    code = code.replace('  return {top,tint};','  return {top,tint,sunStart,valleyStart};')
    code += """
const begin=performance.now(), {top,tint,sunStart,valleyStart}=makeSurface(), end=performance.now();
console.error(JSON.stringify([sunStart-begin,valleyStart-sunStart,end-valleyStart,end-begin]));
process.stdout.write(Buffer.from(top.buffer));
process.stdout.write(Buffer.from(tint.buffer));
"""
    data = subprocess.run(['node','-e',code],capture_output=True,check=True)
    top = np.frombuffer(data.stdout,np.float32,count=2304*2560)
    tint = np.frombuffer(data.stdout,np.uint8,offset=top.nbytes).reshape(2560,2304,4)
    if tint.max()==0 or not np.isfinite(top).all():
        raise ValueError('Empty surface')
    Image.fromarray(tint[:,:,2]).save(folder/'map.png',compress_level=1)
    return top,tint,json.loads(data.stderr)


def draw(folder,js):
    top,tint,stages = surface(js,folder)
    init_gl()
    count = terrain(js,top,tint,.4,False)
    raw = target(2,3031,1704)
    rb = handle(gl.glGenRenderbuffers)
    gl.glBindRenderbuffer(0x8D41,rb)
    gl.glRenderbufferStorage(0x8D41,0x81A6,3031,1704)
    gl.glFramebufferRenderbuffer(FRAMEBUFFER,0x8D00,0x8D41,rb)
    gl.glViewport(0,0,3031,1704)
    gl.glEnable(0x0B71)
    gl.glDepthFunc(0x0203)
    gl.glEnable(0x0B44)
    gl.glDisable(0x0BD0)
    times = []
    for _ in range(4):
        gl.glClear(0x4100)
        gl.glFinish()
        start = perf_counter()
        gl.glDrawElementsInstanced(4,count,0x1403,None,360)
        gl.glFinish()
        times.append(round(1000*(perf_counter()-start),3))
        check_gl()
    gl.glDisable(0x0B71)
    dest = target(3,2048,1152)
    post = re.findall(r'fragmentShader:`([^`]+)`',js)[-1]
    header = HEADER.replace('vec4 color','vec4 displayRGB')+'#define varying in\n#define texture2D texture\n#define gl_FragColor displayRGB\n'
    eye = matrices(.4,False)[0]
    v = .352*940.5-470.25
    focus = (eye[2]-v/(.4+v*eye[2]/5400**2)-3500)/3200
    record = dict(top=sha(top.tobytes()),mineral=sha(tint[:,:,:2].tobytes()),sun=sha(tint[:,:,3].tobytes()),
                  surface_ms=stages,terrain_ms=times[1:],renderer=gl.glGetString(0x1F01).decode())
    for name,n in [('sharp',0),('focus',52)]:
        src = post if n else post[:post.index('        float a=')] + """
        float rnd=rand(gl_FragCoord.xy);
        vec3 s=texture2D(raw,p).rgb; vec3 c=s*s/.45;
""" + post[post.index('        c=c/(1.+c*'):]
        prog = program(VERT,header+src)
        gl.glUniform1i(gl.glGetUniformLocation(prog,b'raw'),2)
        gl.glUniform1f(gl.glGetUniformLocation(prog,b'focus'),C.c_float(focus))
        pixels,record[name+'_ms'] = measure(prog,dest)
        Image.fromarray(pixels[:,:,:3]).save(folder/(name+'.png'),compress_level=1)
    (folder/'draw.json').write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    folder = Path(sys.argv[1])
    draw(folder,(folder/'study.js').read_text())
