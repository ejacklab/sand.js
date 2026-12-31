"""One SRR checker. Render the exact study generated from the selected check inputs."""
import ctypes as C
from io import BytesIO
import json
from pathlib import Path
import subprocess
from time import perf_counter

import numpy as np
from PIL import Image

import study12 as study
import replay
from capture import sha
from checks import save

engine = None
sha_depth = 'b3979f0b5293c87f084edf2b6b730a27de0d1ffda566eacccc29d284150e1318'


def terrain(js):
    src = study.observe(js).split('function render(){')[0]
    start = study.PROBE if study.PROBE in src else study.START
    src = src.replace(start,'const a0=performance.now();\n'+start)
    src = src.replace(study.END,'const a1=performance.now();\n'+study.END)
    src = src.replace('return {top,tint};','return {top,tint,a0,a1};')
    src = 'const document={querySelector:()=>null};\n'+src+"""
const raw=new Float32Array(W*H), begin=performance.now();
const {top,tint,a0,a1}=makeSurface();
console.error(JSON.stringify([a0-begin,a1-a0,performance.now()-begin]));
for(const a of [top,tint,raw])process.stdout.write(Buffer.from(a.buffer));
"""
    proc = subprocess.run(['node','-e',src],capture_output=True,check=True)
    a = np.frombuffer(proc.stdout,np.float32).reshape(3,2560,2304)
    return a[0],a[1].view(np.uint8).reshape(2560,2304,4),a[2],json.loads(proc.stderr)


def capture(r,material):
    gl = r.gl
    gl.glActiveTexture(0x84C0+1)
    gl.glBindTexture(replay.TEXTURE,r.maps[1])
    gl.glTexSubImage2D(replay.TEXTURE,0,0,0,2304,2560,replay.RGBA,replay.BYTE,C.c_void_p(material.ctypes.data))
    replay.check(gl)
    if not hasattr(r,'sharp'):
        r.terrain = r.compile(r.source)
        d = r.draws[1]
        frag = d['fragment']
        frag = frag[:frag.index('        float a=')]+"""
        float rnd=rand(gl_FragCoord.xy);
        vec3 s=texture2D(raw,p).rgb;
        vec3 c=s*s/.45;
"""+frag[frag.index('        c=c/(1.+c*'):]
        r.sharp = replay.program(gl,d['vertex'],frag)
    times = {}
    outputs = {}
    for key,program,i in [('cache',r.terrain,0),('sharp',r.sharp,1),('focus',r.focus,1)]:
        samples = []
        for _ in range(4):
            before = perf_counter()
            r.draw(program,i)
            samples.append(round(1e3*(perf_counter()-before),3))
        times[key] = samples[1:]
        outputs[key] = r.pixels(i)
    return outputs,times


def check(obs):
    global engine
    name = obs['name']
    path = Path(obs['path'])
    path.mkdir(exist_ok=True)
    js = study.source(name)
    base,page = study.study()
    html = page.replace(base,js).encode()
    if (sha(js.encode()),sha(html))!=(obs['js'],obs['page']):
        raise ValueError('Source changed')
    subprocess.run(['node','--check'],input=js.encode(),check=True)
    height,tint,raw,ms = terrain(js)
    if not np.isfinite(raw).all() or raw.min()<0 or raw.max()>1.000001:
        raise ValueError('Invalid visibility')
    if engine is None:
        engine = replay.Replay()
    if not engine.gl.glGetString(0x1F01):
        raise ValueError('No current GLES context')
    outputs,draw = capture(engine,tint)
    if any(not im[:,:,:3].any() for im in outputs.values()):
        raise ValueError('Empty draw')
    depth = sha(outputs['cache'][:,:,3].tobytes())
    if depth!=sha_depth:
        raise ValueError('Incorrect geometry or readback')
    focus = outputs['focus'][:,:,:3]
    if name=='original' and not np.array_equal(focus,np.array(Image.open(study.D3.parent/'Sand-Study-01.png').convert('RGB'))):
        raise ValueError('Baseline mismatch')
    files = {'preview.html':html,'visibility.f32':raw.tobytes()}
    if name=='original':
        files['top.f32'] = height.tobytes()
    for label,im in [('sun',tint[:,:,3]),('sharp',outputs['sharp'][:,:,:3]),('focus',focus)]:
        stream = BytesIO()
        Image.fromarray(im).save(stream,'PNG',compress_level=1)
        files[label+'.png'] = stream.getvalue()
    data = dict(top=sha(height.tobytes()),mineral_ao=sha(tint[:,:,:3].tobytes()),
                depth=sha(outputs['cache'][:,:,3].tobytes()),scene=engine.scene_sha,driver=engine.driver,
                generation_ms=ms,draw_ms=draw,js=obs['js'],page=obs['page'])
    files['run.json'] = (json.dumps(data,indent=2)+'\n').encode()
    for key,value in files.items():
        save(path/key,value)
    return {k:sha(v) for k,v in files.items()}
