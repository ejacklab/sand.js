"""Controlled x and y crests. All distances and heights are in grid cells."""
import json
import math
import subprocess

import numpy as np

from study12 import E, R, observe, part, source

STEP = 1.13
NAMES = ('original', 'probe', 'hard', 'pcss', 'center', 'disk5', 'adaptive')


def disk_fraction(t):
    t = np.clip(t, -1, 1)
    return .5+(np.arcsin(t)+t*np.sqrt(1-t*t))/np.pi


def truth(e, r, m, d, h):
    # Fraction of a unit disk satisfying d*ray.z > (h-m*d)*ray.x.
    c, s = math.cos(e), math.sin(e)
    z = (h-m*d)/math.sqrt(2)
    return disk_fraction((d*s-z*c)/(math.tan(r)*np.hypot(z, d*c+z*s)))


def block(name, e, r):
    if name in ('original', 'probe'):
        return part(observe(source(name)))
    from methods import scan
    js = scan(name, e, r)
    if js.count('255*visibility;') != 1:
        raise ValueError(name)
    return js.replace('255*visibility;', '255*(raw[p]=visibility);')


RUN = """
const {blocks,tests,step}=JSON.parse(require('fs').readFileSync(0,'utf8'));
const kernels=blocks.map(b=>new Function('W','H','top','tint','step','raw','clamp',b));
const clamp=x=>Math.min(1,Math.max(0,x));
const answers=[];
for(const {axis,m,distances,heights,ids} of tests){
    const W=Math.max(...distances)+10,H=W;
    const top=new Float32Array(W*H),raw=new Float32Array(W*H);
    const tint=new Uint8Array(W*H*4), crest=[], rx=[];
    for(let y=0;y<H;y++)for(let x=0;x<W;x++){
        const d=axis==='x'? W-5-x : y-4;
        if(d===0)crest.push(y*W+x);
        top[y*W+x]=step*m*d;
    }
    for(const d of distances){
        const x=axis==='x'? W-5-d : 3;
        const y=axis==='x'? H-4 : 4+d;
        rx.push(y*W+x);
    }
    const results={};
    for(const [name,i] of Object.entries(ids)){
        const line=[];
        for(const h of heights){
            for(const p of crest)top[p]=step*h;
            raw.fill(NaN);
            kernels[i](W,H,top,tint,step,raw,clamp);
            for(const p of rx){
                if(!Number.isFinite(raw[p]))throw Error(name+' missing sample');
                line.push(raw[p]);
            }
        }
        results[name]=line;
    }
    answers.push(results);
}
console.log(JSON.stringify(answers));
"""


def profiles():
    blocks, tests = [], []
    for e, r, slopes in ((E, R, [0, .08]), (math.radians(22), R, [0, .08]), (E, 2*R, [0])):
        names = NAMES if e == E and r == R else NAMES[2:]
        ids = {}
        for name in names:
            ids[name] = len(blocks)
            blocks.append(block(name, e, r))
        for m in slopes:
            ratio = m+math.sqrt(2)*math.tan(e)
            for axis in ('x', 'y'):
                for d in (4, 16, 48):
                    h = ratio*d
                    # Dense physical scale plus a wider sweep for the legacy ramps.
                    radius = math.sqrt(2)*math.tan(r)*d/math.cos(e)**2
                    outer = np.linspace(-1.5-.08*d, 1.5+.08*d, 81)
                    inner = np.linspace(-1.3, 1.3, 81)*radius
                    hs = np.unique(np.maximum(0, h+np.r_[outer, inner])).tolist()
                    tests.append(dict(axis=axis, e=e, r=r, m=m, d=d, h=h,
                                      distances=[d], heights=hs, ids=ids))
                if e == E and r == R and m == 0:
                    for d in (4, 16, 48, 96):
                        h = ratio*d
                        ds = list(range(max(1, d-28), d+29))
                        tests.append(dict(axis=axis, e=e, r=r, m=m, d=d, h=h,
                                          distances=ds, heights=[h], ids=ids))
    args = dict(blocks=blocks, tests=tests, step=STEP)
    proc = subprocess.run(['node', '-e', RUN], text=True, input=json.dumps(args),
                          stdout=subprocess.PIPE, check=True)
    for test, results in zip(tests, json.loads(proc.stdout), strict=True):
        test.pop('ids')
        ds, hs = np.array(test['distances']), np.array(test['heights'])
        v = truth(test['e'], test['r'], test['m'], ds, hs)
        yield test, {'analytic': v.tolist(), **results}


def measure(test, values):
    # Always traverse from dark to clear. Interpolate the first crossing.
    spatial = len(test['distances']) > 1
    x = np.array(test['distances'] if spatial else test['heights'][::-1])
    v = np.array(values if spatial else values[::-1])
    def crossing(q):
        idx = np.flatnonzero((v[:-1] <= q) & (v[1:] >= q) & (np.diff(v) > 0))
        if not idx.size:
            return None
        i = idx[0]
        return float(x[i]+(q-v[i])*(x[i+1]-x[i])/(v[i+1]-v[i]))
    a, b, c = map(crossing, (.1, .5, .9))
    result = dict(crossings=[a,b,c], reversals=int((np.diff(v) < -.05).sum()),
                  interior=int(((v > .1) & (v < .9)).sum()),
                  width=None, equivalent=None, center_error=None)
    if b is not None:
        result['center_error'] = b-(test['d'] if spatial else test['h'])
    if a is not None and c is not None:
        result['width'] = abs(c-a)
        if not spatial and a*c > 0:
            result['equivalent'] = test['h']*test['d']*(1/c-1/a)*math.hypot(1, test['m'])
    return result


def summarize(rows, name):
    cases = [x for x in rows if name in x['stats']]
    stats = [x['stats'][name] for x in cases]
    resolved = [i for i,s in enumerate(stats) if s['width'] is not None and s['interior']]
    errors = [abs(stats[i]['width']/cases[i]['stats']['analytic']['width']-1) for i in resolved]
    offsets = [abs(s['center_error']) for s in stats if s['center_error'] is not None]
    groups = {}
    for case, s in zip(cases, stats):
        key = (case['axis'],case['e'],case['r'],case['m'])
        groups.setdefault(key, []).append(s['width'] if s['interior'] else None)
    growing = sum(None not in ws and all(np.diff(ws)>0) for ws in groups.values())
    return dict(cases=len(cases), resolved=len(resolved),
                missing=sum(s['width'] is None for s in stats),
                median_relative_error=float(np.median(errors)) if errors else None,
                max_abs_center_error=max(offsets, default=None),
                reversals=sum(s['reversals'] for s in stats),
                growing=int(growing), groups=len(groups))


def evaluate():
    result = dict(height=[], spatial=[])
    for test, data in profiles():
        stats = {name: measure(test, values) for name,values in data.items()}
        key = 'height' if len(test['distances']) == 1 else 'spatial'
        result[key].append(dict(**test, profiles=data, stats=stats))
    result['summary'] = {n:summarize(result['height'], n) for n in NAMES}
    return result


if __name__ == '__main__':
    print(json.dumps(evaluate(), allow_nan=False))
