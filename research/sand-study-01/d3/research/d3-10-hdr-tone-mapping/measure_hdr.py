"""Keep linear and displayed measurements separate."""
from io import BytesIO
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from operators import tone
from storage import FORMATS
from checks import verified
from srr.checkpoints import digest, read_record

Y=np.array([.2126,.7152,.0722],dtype='f')
REGIONS={'focus':(770,275,1278,405),'blur':(770,864,1278,1010),
         'rim':(515,245,770,285),'hollow':(515,350,770,400)}
CURVES=['original','probe','reinhard','aces','agx','knee','partial']


def checkpoint(folder, name):
    """Use the SRR job itself. Replays can create multiple summaries of one job."""
    paths = list(folder.glob(f'{name}-????????????????.json'))
    if len(paths) != 1:
        raise ValueError(f'Expected one SRR record for {name} in {folder}, found {len(paths)}')
    record = read_record(paths[0])
    inputs = record['inputs']
    if inputs['check'] != name or paths[0].name != f'{name}-{digest(inputs)[:16]}.json':
        raise ValueError(f'Wrong SRR record for {name}')
    return inputs['observations'], record['result']


def native(root, name, filename):
    """Decode only the bytes whose digest matched the recorded output."""
    obs, outputs = checkpoint(root, name)
    if name in CURVES:
        _, plain = checkpoint(root, 'plain')
        if obs['effective'][1:] != [plain['linear-lens.npy'], plain['byte.png']]:
            raise ValueError(f'{name} used different lens or control data')
    return BytesIO(verified(root/name/filename, outputs[filename]))


def browser_inputs(root):
    data, frames = {}, {}
    for name in ('baseline', 'D3-10'):
        obs, result = checkpoint(root/'browser', name)
        if 'png_sha' not in result or result['png'] != f"{name}-{result['png_sha'][:16]}.png":
            raise ValueError(f'Expected a rendered frame for {name}')
        if name == 'D3-10':
            baseline = data['baseline']
            reference = dict(file=baseline['png'], sha=baseline['png_sha'])
            if obs['amount'] != 1 or obs['reference'] != reference:
                raise ValueError('Wrong D3-10 strength or baseline')
        frames[name] = verified(root/'browser'/result['png'], result['png_sha'])
        data[name] = result

    folder = root/'validated'
    validated = {}
    for name in ('supported', 'forced', 'knee', 'probe'):
        _, result = checkpoint(folder, name)
        frames[name] = verified(folder/(name+'.png'), result['png'])
        validated[name] = result
    if validated != json.loads((folder/'capability.json').read_text()):
        raise ValueError('Capability results disagree with SRR')
    # Preserve the shared workflow's sorted control fields in browser.json.
    data = {key: dict(sorted(row.items())) for key, row in sorted(data.items())}
    data.update(validated)
    return data, frames


def rgb(stream):
    with Image.open(stream) as image:
        return np.asarray(image.convert('RGB'), dtype='f')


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
    control={k:np.load(native(root,'plain','float-'+k+'.npy')) for k in ['raw','lens']}
    ref={k:v[:,:,:3] for k,v in control.items()}
    for scene in ['plain','beck','glints']:
        row=out[scene]=json.load(native(root,scene,'stats.json'))
        comparison=ref if scene=='plain' else {
            k:np.load(native(root,scene,'linear-'+k+'.npy'))[:,:,:3] for k in ['raw','lens']}
        for name,r in row['runs'].items():
            for stage,x in comparison.items():
                data=np.load(native(root,scene,name+'-'+stage+'.npy'))
                r[stage]=radiance(data[:,:,:3],x)
                if stage=='raw':
                    r['over_byte']=int((x.max(2)>1/.45).sum())
                    r['over_wide']=int((x.max(2)>1/.1125).sum())
                    r['alpha_max_error_vs_float']=float(abs(data[:,:,3]-control['raw'][:,:,3]).max())
            r['display']=display(rgb(native(root,scene,name+'.png')))
    return out


def chroma(c):
    return c/np.maximum(c.sum(-1,keepdims=True),1e-12)


def curves(root):
    a=np.load(native(root,'plain','linear-lens.npy'))[:,:,:3]
    bright=a.max(2)>1
    ref=a[bright]
    out={}
    for name in CURVES:
        row=out[name]=json.load(native(root,name,'stats.json'))
        for tag,s in row.items():
            image=rgb(native(root,name,tag+'.png'))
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
    data, frames = browser_inputs(root)
    pairs = [('baseline', 'plain', 'byte'), ('D3-10', 'plain', 'probe'),
             ('supported', 'partial', 'fixed'), ('probe', 'probe', 'fixed'),
             ('knee', 'knee', 'fixed')]
    for key, name, frame in pairs:
        src = rgb(BytesIO(frames[key]))
        reference = rgb(native(root, name, frame+'.png'))
        data[key]['native_mae'] = float(abs(src-reference).mean())
    return data


if __name__=='__main__':
    root,out=map(Path,sys.argv[1:3])
    reports = {fn.__name__:fn(root) for fn in (browser, curves, storage)}
    out.mkdir(exist_ok=True,parents=True)
    for name, report in reports.items():
        (out/(name+'.json')).write_text(json.dumps(report,indent=2,allow_nan=False))
