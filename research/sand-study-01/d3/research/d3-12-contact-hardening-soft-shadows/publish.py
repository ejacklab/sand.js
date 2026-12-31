"""Rebuild all published measurements and plates from verified bytes."""
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

import evidence
from evidence import NAMES
from checks import verified,save
from capture import sha
from study12 import part,source


def rgb(b):
    return np.asarray(Image.open(BytesIO(b)).convert('RGB'))


def delta(a,b):
    diff = np.abs(a.astype(np.int16)-b)
    return dict(changed=int(np.any(diff,axis=2).sum()),mae=float(diff.mean()))


def picture(a,base):
    y = a@[.2126,.7152,.0722]
    def detail(z):
        return float(sum(np.abs(np.diff(z,axis=i)).mean() for i in (0,1))/2)
    upper = y[128:192,440:560].reshape(64,12,10).mean((0,2))
    lower = y[690:760,825:865].reshape(7,10,40).mean((1,2))
    field = a[250:400,1300:1600].mean((0,1))
    return dict(**delta(a,base),hollow=y[350:400,515:770].mean(),rim=y[245:285,515:770].mean(),
                warmth=field[0]-field[2],field_rgb=field.tolist(),
                texture=[detail(z) for z in (y[345:405,500:700],y[250:400,1300:1600],
                                              y[391:416,335:440],y[940:1090,900:1200])],
                upper=upper.tolist(),lower=lower.tolist(),
                peaks=[float(np.max(np.abs(np.diff(z)))) for z in (upper,lower)])


def encode(obj):
    return (json.dumps(obj,indent=1,sort_keys=True,allow_nan=False)+'\n').encode()


def artifact(obs,n,k):
    return verified(Path(obs['root'])/n/k,obs['frames'][n][k])


def measure(root):
    obs,data = evidence.read(root)
    metrics = json.loads(data['metrics.json'])
    samples = np.load(BytesIO(data['samples.npy']))
    table = {}
    for n in NAMES:
        meta = json.loads(artifact(obs,n,'run.json'))
        table[n] = dict(meta=meta,lines=len(part(source(n)).splitlines()))
        v = np.frombuffer(artifact(obs,n,'visibility.f32'),np.float32)
        if not np.array_equal(v[samples[:,0].astype(int)],samples[:,3+sorted(NAMES).index(n)]):
            raise ValueError('Profile mismatch')
        table[n]['mean_visibility'] = float(v.mean())
        for view in ('focus','sharp'):
            def frame(k):
                return rgb(artifact(obs,k,view+'.png'))
            a = frame(n)
            out = picture(a,frame('original'))
            out['vs_hard'] = delta(a,frame('hard'))
            out['vs_disk5'] = delta(a,frame('disk5'))
            out['vs_probe'] = delta(a,frame('probe'))
            table[n][view] = out
    if table['zero']['focus']['changed'] or table['zero']['sharp']['changed']:
        raise ValueError('Failed zero control')
    f = table['probe']['focus']
    if f['changed']!=1062560 or round(f['mae'],5)!=.56963:
        raise ValueError('Pilot not reproduced')
    metrics.update(images=table,hashes=obs['frames'],environment=obs['env'],helpers=obs['helpers'])
    csv = BytesIO()
    np.savetxt(csv,samples,delimiter=',',fmt='%.9g',comments='',header=','.join(['index','ref512','ref2048']+sorted(NAMES)))
    return {'data.json':encode(metrics),'walls.json':data['walls.json'],'samples.csv':csv.getvalue()}


def png(a):
    stream = BytesIO()
    Image.fromarray(a).save(stream,format='PNG')
    return stream.getvalue()


def images(root):
    obs,_ = evidence.read(root)
    result = {}
    rows = ['original','probe','pcss','center','disk5','adaptive']
    for view in ('focus','sharp'):
        plates = []
        for n in rows:
            a = rgb(artifact(obs,n,view+'.png'))
            if view=='focus' and n in ['original','probe','disk5']:
                result[n+'.png'] = png(a)
            if n=='original':
                b = a
            if n=='disk5':
                result[view+'-diff.png'] = png(np.minimum(255,5*np.abs(a.astype(np.int16)-b)).astype(np.uint8)[185:465,300:1000])
            plates.append(np.hstack([a[y:y+128,x:x+192] for x,y in [(380,95),(750,660),(305,325),(1350,302),(910,955)]]))
        result[view+'-crops.png'] = png(np.vstack(plates))
    maps = []
    for n in rows:
        v = np.frombuffer(artifact(obs,n,'visibility.f32'),np.float32).reshape(2560,2304)
        maps.append(np.hstack([v[960:1088,768:1024],v[1500:1628,1160:1416],v[2070:2198,1000:1256]]))
    result['visibility.png'] = png(np.round(np.vstack(maps)*255).astype(np.uint8))
    return result


def report(root,products):
    # The frame hashes alone say nothing about the numbers copied into the table.
    current = measure(root)
    for key,value in current.items():
        if products.get(key)!=value:
            raise ValueError('Report input changed: '+key)
    d = json.loads(current['data.json'])
    lines = ['# Measured results','',
             '| Kernel | Uniform MAE | Edge MAE | Partial MAE | Scan ms | Surface ms | Cache ms | Focus ms | Lines |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for n in NAMES:
        m = d['images'][n]
        t = m['meta']
        numbers = [d['results'][k][n]['mae'] for k in ('uniform','edge','partial')]
        times = t['generation_ms'][1:]+[np.median(t['draw_ms'][k]) for k in ('cache','focus')]
        lines.append('| '+n+' | '+''.join(f'{x:.5f} | ' for x in numbers)+''.join(f'{x:.1f} | ' for x in times)+str(m['lines'])+' |')
    for view in ('focus','sharp'):
        lines += ['', '## '+view.title(),'','| Kernel | RGB MAE | Hollow | Rim | Warmth | Interior | Field | Lip | Near | Upper | Lower | Look screen |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|']
        for n in NAMES:
            z = d['images'][n][view]
            c = d['images']['original'][view]
            ok = (abs(z['hollow']-c['hollow'])<=2 and abs(z['warmth']-c['warmth'])<=5
                  and abs((z['rim']-z['hollow'])/(c['rim']-c['hollow'])-1)<=.1
                  and all(abs(a/b-1)<=.1 for a,b in zip(z['texture'],c['texture'])))
            nums = [z[k] for k in ('mae','hollow','rim','warmth')]+z['texture']+z['peaks']
            lines.append('| '+n+' | '+''.join(f'{x:.3f} | ' for x in nums)+('PASS' if ok else 'FAIL')+' |')
    return ('\n'.join(lines)+'\n').encode()


def build(root,out):
    products = measure(root)
    products.update(images(root))
    products['RESULTS.md'] = report(root,products)
    products['manifest.json'] = encode({k:sha(v) for k,v in products.items()})
    out.mkdir(exist_ok=True)
    for k,b in products.items():
        if (out/k).exists():
            verified(out/k,sha(b))
    for k,b in products.items():
        save(out/k,b)
    for k,b in products.items():
        verified(out/k,sha(b))
    print('Verified',len(products),'products')


if __name__=='__main__':
    build(*map(lambda x:Path(x).resolve(),sys.argv[1:]))
