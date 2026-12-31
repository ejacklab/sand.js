"""Raw vertex comparisons, including references independent of the JS kernels."""
import json
from pathlib import Path
import subprocess

import numpy as np

from study12 import E,R,observe,source,part
from test_disk import Disk
from checks import save
from capture import sha


def kernel(name):
    return part(observe(source(name)))


def node(js,a):
    return subprocess.run(['node','-e',js],input=a.tobytes(),capture_output=True,check=True).stdout


PRE = """
const buf=require('fs').readFileSync(0),top=new Float32Array(buf.buffer,buf.byteOffset,buf.length/4);
const clamp=x=>Math.min(1, Math.max(0,x)),step=1.13;
"""


def fixtures(names,ref):
    y,x = np.indices((41,41))-20
    def cap(i,j):
        return np.maximum(0,8-1.6*((x-i)**2+(y-j)**2))**.5
    for key,z in dict(flat=x*0,grain=cap(6,-6),cluster=np.maximum.reduce([cap(0,0),cap(3,-3),cap(3,1)]),
                      ridge=np.maximum(0,3-abs(x-y-8)),hollow=-np.maximum(0,9-(x*x+y*y)/20)).items():
        grid = np.array(z*1.13,np.float32)
        truth = ref(grid,np.arange(grid.size),2048)
        for name in names:
            js = PRE+'const W=41,H=41,raw=new Float32Array(W*H),tint=new Uint8Array(W*H*4);\n'
            result = node(js+kernel(name)+'\nprocess.stdout.write(Buffer.from(raw.buffer));',grid)
            v = np.frombuffer(result,np.float32)
            mask = (abs(x)<19)&(abs(y)<19)
            yield key,name,dict(**stats(v[mask.ravel()],truth[mask.ravel()]),
                                center=float(v[840]),expected=float(truth[840]),
                                minimum=float(v[mask.ravel()].min()))


def stats(v,t):
    err = np.abs(v-t)
    def rate(mask,fail):
        return float(fail[mask].mean()) if mask.any() else None
    return dict(n=len(v),mae=float(err.mean()),bias=float((v-t).mean()),p99=float(np.quantile(err,.99)),
                worst=float(err.max()),leak=rate(t<.01,v>.1),false_shadow=rate(t>.99,v<.9),
                dark=int((t<.01).sum()),clear=int((t>.99).sum()))


def timing(name,grid):
    js = PRE+"""
    const W=Math.sqrt(top.length),H=W,tint=new Uint8Array(W*H*4),raw=new Float32Array(W*H);
    function scan(){
    """+kernel(name)+"""
    }
    scan();
    const times=[];
    for(let i=0;i<3;i++){
      const t=performance.now();scan();times.push(performance.now()-t);
    }
    console.log(JSON.stringify(times));
    """
    return {str(2*n):json.loads(node(js,grid[1280-n:1280+n,1152-n:1152+n])) for n in (128,256,512)}


def check(obs):
    import run
    root = Path(obs['root'])
    names = list(obs['frames'])
    fields = {}
    for name in names:
        files = run.frame(root,name,obs['env'])
        for key,d in obs['frames'][name].items():
            if sha(files[key])!=d:
                raise ValueError('Changed input')
        fields[name] = np.frombuffer(files['visibility.f32'],np.float32)
        if name=='original':
            grid = np.frombuffer(files['top.f32'],np.float32).reshape(2560,2304)
    Disk.setUpClass()
    def ref(h,idx,n):
        return Disk().value(h,1.13,idx,n,E,-np.pi/4,R,0.)
    rng = np.random.default_rng(83704216)
    a = fields['hard'].reshape(grid.shape)
    edge = (a!=np.roll(a,1,0))|(a!=np.roll(a,1,1))
    edge[[0,-1],:] = False
    edge[:,[0,-1]] = False
    sample = np.r_[rng.choice(a.size,4096,replace=False),rng.choice(np.flatnonzero(edge),2048,replace=False)]
    high = ref(grid,sample,2048)
    low = ref(grid,sample,512)
    if not np.isfinite(high+low).all():
        raise ValueError('Invalid reference')
    table = {}
    for key,mask in [('uniform',slice(4096)),('edge',slice(4096,None)),('partial',(high>.01)&(high<.99))]:
        table[key] = {n:stats(v[sample][mask],high[mask]) for n,v in fields.items()}
        table[key]['convergence'] = stats(low[mask],high[mask])
    tests = {}
    for key,n,data in fixtures(names,ref):
        tests.setdefault(key,{})[n] = data
    scale = {n:timing(n,grid) for n in names if n not in ['zero','half']}
    folder = root/'numeric'
    folder.mkdir(exist_ok=True)
    import walls
    wall = walls.evaluate()
    data = dict(results=table,fixtures=tests,scale_ms=scale)
    values = {'walls.json':json.dumps(wall,allow_nan=False).encode(),'metrics.json':json.dumps(data,allow_nan=False).encode(),
              'samples.npy':np.column_stack([sample,low,high]+[fields[n][sample] for n in sorted(names)])}
    np.save(folder/'samples.npy',values['samples.npy'])
    save(folder/'metrics.json',values['metrics.json'])
    save(folder/'walls.json',values['walls.json'])
    return {k:sha((folder/k).read_bytes()) for k in values}
