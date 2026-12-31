"""Compare the actual JS expressions and a separate C++ triangle visibility integral."""
import argparse
import ctypes as C
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from srr import run_group,prepare_review
from srr.checkpoints import digest
import build
from capture import sha

SCENES = ('flat','single','pair','slit','cluster','ridge','hollow','wall')
STEP = 1.13
SIZE = 241


def scene(name,deg):
    y,x = np.indices((SIZE,SIZE))-SIZE//2
    t = np.deg2rad(deg)
    u,v = np.cos(t)*x+np.sin(t)*y, -np.sin(t)*x+np.cos(t)*y
    def grain(a,b,r=4):
        return 4*np.sqrt(np.maximum(0,1-((u-a)**2+(v-b)**2)/r**2))
    z = 0.*u
    if name=='single':
        z = grain(5,0)
    elif name in ('pair','slit'):
        sep = 6 if name=='pair' else 4.5
        z = np.maximum(grain(sep,0),grain(-sep,0))
    elif name=='cluster':
        for a,b in ((5,0),(-5,0),(0,5),(0,-5),(6,6),(-6,-6)):
            z = np.maximum(z,grain(a,b))
    elif name=='ridge':
        z = 6*np.maximum(0,1-abs(u-4)/3)
    elif name=='wall':
        z = 9*np.maximum(0,1-abs(u-4)/1.1)
    elif name=='hollow':
        z = -13*np.maximum(0,1-(u/15)**2-(v/11)**2)
    elif name!='flat':
        raise ValueError(name)
    return np.ascontiguousarray(z*STEP,np.float32)


def evaluate(path,grid,idx,methods):
    h,w = grid.shape
    grid.tofile(path/'field.bin')
    idx.tofile(path/'points.bin')
    code = f"""
const fs=require('fs'),W={w},H={h},step={STEP},top=new Float32Array(fs.readFileSync('field.bin').buffer);
const raw=fs.readFileSync('points.bin'),indices=new Int32Array(raw.buffer,raw.byteOffset,raw.length/4);
const result=[];
"""
    for method in methods:
        code+='(function(){'+build.extract(method)+"""
const values=[];
for(const p of indices) values.push(point(p%W,Math.floor(p/W),p,top[p]));
result.push(values);
})();
"""
    code+='console.log(JSON.stringify(result));'
    values = np.array(json.loads(subprocess.check_output(['node','-e',code],cwd=path)),float)
    if not np.isfinite(values).all() or values.min()<0 or values.max()>1:
        raise ValueError('Invalid JS result')
    return dict(zip(methods,values,strict=True))


def check(obs):
    path = Path(obs['folder'])
    path.mkdir(parents=True,exist_ok=True)
    so = path/'rays.so'
    subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC','reference.cpp','-o',so],check=True)
    visibility = C.CDLL(str(so)).visibility
    fp = np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
    ip = np.ctypeslib.ndpointer(dtype=np.int32,flags='C_CONTIGUOUS')
    visibility.argtypes = [fp,C.c_int,C.c_int,C.c_float,ip,C.c_int,C.c_int,C.c_float,fp]
    visibility.restype = None
    methods = list(obs['methods'])
    def case(key,grid,idx,count):
        idx = np.ascontiguousarray(idx,np.int32)
        def ref(n,r):
            data = np.empty(idx.size,np.float32)
            visibility(grid,*grid.shape[::-1],STEP,idx,idx.size,n,r,data)
            return data
        true = ref(count,24)
        results = evaluate(path,grid,idx,methods)
        results['constant'] = np.full_like(true,true.mean())
        results['halfSamples'] = ref(count//2,24)
        if key.startswith('real'):
            for r in (6,96):
                results['range'+str(r)] = ref(count,r)
        summary = {}
        for method,values in results.items():
            err = values-true
            summary[method] = dict(mae=float(abs(err).mean()),bias=float(err.mean()),
                                    p95=float(np.quantile(abs(err),.95)),center=float(values[0]),
                                    matched=float(abs(err-err.mean()).mean()))
        np.savez(path/(key+'.npz'),indices=idx,reference=true,**results)
        return dict(n=int(idx.size),reference=float(true[0]),mean=float(true.mean()),methods=summary)
    report = {}
    rng = np.random.default_rng(83704216)
    top = np.fromfile(obs['top'],np.float32).reshape(2560,2304)
    y,x = np.indices(top.shape,dtype=np.int32)
    belt = (x<96)|(x>=2304-96)|(y<96)|(y>=2560-96)
    for key,mask,n in [('real',~belt,4096),('realEdge',belt,768)]:
        report[key] = case(key,top,rng.choice(np.flatnonzero(mask),n,replace=False),1024)
    y,x = np.mgrid[-8:9:2,-8:9:2]+SIZE//2
    idx = np.roll((y*SIZE+x).ravel(),-40)
    interior = np.load(path/'real.npz')['indices']
    report['convergence'] = case('convergence',top,interior[:256],8192)
    for name in SCENES:
        rows = []
        for angle in range(0,180,15) if name!='flat' else [0]:
            rows.append(case(name+str(angle),scene(name,angle),idx,2048))
        report[name] = rows
    dest = path/'visibility.json'
    dest.write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    return {f.name:sha(f.read_bytes()) for f in [dest,*sorted(path.glob('*.npz'))]}


def run(root,top,methods):
    obs = dict(methods={m:sha(build.extract(m).encode()) for m in methods},top=str(top),
               height=sha(top.read_bytes()),cpp=sha(Path('reference.cpp').read_bytes()),
               driver=sha(Path(__file__).read_bytes()),numpy=np.__version__,python=sys.version,
               node=subprocess.check_output(['node','-v'],text=True),compiler=subprocess.check_output(['g++','--version'],text=True))
    if obs['height']!='8e05831de5a2470eb9f1a2781e3ab9e1cc03aed08cbee130b725c0ce78456962':
        raise ValueError('Expected the verified Study 01 elevation array')
    path = root/('grid-'+digest(obs)[:16])
    obs['folder'] = str(path)
    result = run_group(root,{'visibility':(sys.modules[__name__],obs)})
    for file,expected in result['visibility'].result.items():
        if sha((path/file).read_bytes())!=expected:
            raise ValueError('Evidence changed '+file)
    print(prepare_review(root,'sky',result,required={'visibility'},
                         instructions='Verify rotation residuals, flat and obstruction. Challenge the contact ranking.'))
    print(path,'REUSE' if result['visibility'].reused else 'PASS')


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('top',type=Path)
    cli.add_argument('extra',nargs='*')
    args = cli.parse_args()
    run(args.root.resolve(),args.top.resolve(),('original','probe',*build.FIRST,*args.extra))
