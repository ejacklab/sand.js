"""Keep linear and displayed measurements separate."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from operators import tone
from storage import FORMATS

Y=np.array([.2126,.7152,.0722],dtype='f')
REGIONS={'focus':(770,275,1278,405),'blur':(770,864,1278,1010),
         'rim':(515,245,770,285),'hollow':(515,350,770,400)}
CURVES=['original','probe','reinhard','aces','agx','knee','partial']


def rgb(p):
    return np.asarray(Image.open(p).convert('RGB'),dtype='f')


def record(path):
    return json.loads((path/'stats.json').read_text())


def display(a):
    y=a@Y
    row=dict(mean=float(y.mean()),warm=float((a[:,:,0]-a[:,:,2]).mean()),
             rails=int((a.max(2)==255).sum()),black=int((a.max(2)==0).sum()),
             p999=float(np.percentile(y,99.9)))
    for name,(x,z,u,v) in REGIONS.items():
        field=y[z:v,x:u]
        row[name]=[float(field.mean()),float(np.mean(np.diff(field)**2)**.5)]
    return row


def radiance(x,reference):
    delta=x-reference
    return dict(peak=float(x.max()),rgb_sum=x.sum((0,1),dtype=float).tolist(),
                relative=float(np.abs(delta).sum(dtype=float)/reference.sum(dtype=float)),
                p50_95_99_999=np.percentile(x.max(2),[50,95,99,99.9]).tolist(),
                lost_positive=int(((reference>0)&(x==0)).sum()),
                max_error=float(abs(delta).max()))


def storage(root):
    out={}
    ref={k:np.load(root/'plain'/('float-'+k+'.npy'))[:,:,:3] for k in ['raw','lens']}
    for scene in ['plain','beck','glints']:
        p=root/scene
        row=out[scene]=record(p)
        comparison=ref if scene=='plain' else {
            k:np.load(p/('linear-'+k+'.npy'))[:,:,:3] for k in ['raw','lens']}
        for name,r in row['runs'].items():
            for stage,x in comparison.items():
                data=np.load(p/(name+'-'+stage+'.npy'))
                r[stage]=radiance(data[:,:,:3],x)
                if stage=='raw':
                    r['over_byte']=int((x.max(2)>1/.45).sum())
                    r['over_wide']=int((x.max(2)>1/.1125).sum())
                    r['alpha_max_error_vs_float']=float(abs(data[:,:,3]-np.load(
                        root/'plain/float-raw.npy',mmap_mode='r')[:,:,3]).max())
            r['display']=display(rgb(p/(name+'.png')))
    return out


def chroma(c):
    return c/np.maximum(c.sum(-1,keepdims=True),1e-12)


def curves(root):
    a=np.load(root/'plain/linear-lens.npy')[:,:,:3]
    bright=a.max(2)>1
    ref=a[bright]
    out={}
    for name in CURVES:
        row=out[name]=record(root/name)
        for tag,s in row.items():
            image=rgb(root/name/(tag+'.png'))
            s.update(display(image))
            values=tone(name,ref*2**s['ev'])
            s['bright_count']=len(values)
            s['pre_display_rail']=int((values.max(1)>=1).sum())
            s['bright_chroma_L1']=float(np.abs(chroma(values.clip(0,1))-chroma(ref)).sum(1).mean())
            s['bright_mean']=image[bright].mean(0).tolist()
        ramp=np.geomspace(.0001,64,4096)[:,None]*np.ones(3)
        gray=tone(name,ramp)
        assert np.isfinite(gray).all() and (np.diff(gray,axis=0)>=-1e-10).all()
        codes=np.rint(np.clip(gray,0,1)**(1/2.2)*255)
        row['gray_codes_1_to_64']=[len(np.unique(col)) for col in codes[ramp[:,0]>=1].T]
        minerals=np.array([[6,.3,.08],[.07,3,.6],[.2,.4,9],[4,2,.3]])
        converted=tone(name,minerals).clip(0,1)
        row['mineral_linear']=converted.tolist()
        row['mineral_chroma_L1']=np.abs(chroma(converted)-chroma(minerals)).sum(1).tolist()
    return out


def browser(root):
    summary=max((root/'browser').glob('summary-hdr-control-*.json'),key=lambda p:p.stat().st_mtime_ns)
    data={k:v['result'] for k,v in json.loads(summary.read_text())['evidence'].items()}
    data.update(json.loads((root/'validated/capability.json').read_text()))
    for key,path in [('baseline','plain/byte.png'),('D3-10','plain/probe.png'),('supported','partial/fixed.png'),('probe','probe/fixed.png'),('knee','knee/fixed.png')]:
        src=(root/'browser'/data[key]['png']) if key in ('baseline','D3-10') else root/'validated'/(key+'.png')
        data[key]['native_mae']=float(abs(rgb(src)-rgb(root/path)).mean())
    return data


if __name__=='__main__':
    root,out=map(Path,sys.argv[1:3])
    out.mkdir(exist_ok=True,parents=True)
    for fn in (curves,storage,browser):
        (out/(fn.__name__+'.json')).write_text(json.dumps(fn(root),indent=2,allow_nan=False))
