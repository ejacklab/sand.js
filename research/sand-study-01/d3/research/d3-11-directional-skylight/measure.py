"""Read only matching current SRR checkpoints, always from the bytes being verified."""
from io import BytesIO
from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image
from sky import WAVES, D3, source, plan
from run import environment, sha, verified, render
from srr.checkpoints import read_record, digest

REGIONS = dict(H=(515,350,770,400), R=(515,245,770,285), I=(500,345,700,405),
               F=(1300,250,1600,400), lip=(335,391,440,416), blur=(900,940,1200,1090))


def frames(folder,waves):
    env = environment()
    reference = None
    seen = {}
    for wave in waves:
        for name in WAVES[wave]:
            code = sha(source(name,plan(wave)).encode())
            if name in seen:
                if seen[name]!=code:
                    raise ValueError('Conflicting strength')
                continue
            seen[name] = code
            script = name+'-'+code[:16]+'.js'
            obs = dict(folder=str(folder),name=name,script=script,sha=code,environment=env)
            expected = dict(check=name,observations=obs,source_sha256=sha(Path(render.__file__).read_bytes()))
            files = list(folder.glob(name+'-*.json'))
            if files != [folder/(name+'-'+digest(expected)[:16]+'.json')]:
                raise ValueError('Stale, missing or competing record '+name)
            rec = read_record(files[0])
            if rec['inputs']!=expected:
                raise ValueError('Wrong inputs')
            verified(folder/script,code)
            row = rec['result']
            paths = [name+'-'+key+'.png' for key in ('raw','focus')]
            if set(row['files'])!=set(paths):
                raise ValueError('Unexpected images')
            raw,rgb = [np.array(Image.open(BytesIO(verified(folder/p,row['files'][p])))) for p in paths]
            if rgb.shape!=(1152,2048,3) or raw.shape!=(1704,3031,4):
                raise ValueError((raw.shape,rgb.shape))
            if sha(rgb.tobytes())!=row['rgb'] or sha(raw[:,:,3].tobytes())!=row['alpha']:
                raise ValueError('Decoded bytes changed')
            identity = [row[k] for k in ('alpha','scene','driver')]
            if reference is None:
                if name!='original' or not np.array_equal(rgb,np.array(Image.open(D3.parent/'Sand-Study-01.png').convert('RGB'))):
                    raise ValueError('Wrong baseline')
                reference = identity
            if identity!=reference:
                raise ValueError('Mixed scenes')
            yield name,raw,rgb,dict(shader=code,**row)


def stats(rgb,base):
    y = rgb @ [.2126,.7152,.0722]
    y0 = base @ [.2126,.7152,.0722]
    result = dict(changed=np.any(rgb!=base,2).mean(),visible=(abs(y-y0)>=3).mean(),
                  ceiling=int((rgb.max(2)==255).sum()),retained=(y[y0>=180]>=180).mean())
    for key,(x,a,b,c) in REGIONS.items():
        p = y[a:c,x:b]
        d = sum(abs(np.diff(p,axis=i)).mean() for i in (0,1))/2
        r,g,blue = rgb[a:c,x:b].mean((0,1))
        result[key] = dict(mean=p.mean(),D=d,blue=blue-r,p95=np.percentile(p,95),
                           bands=p.reshape(5,-1).mean(1).tolist())
    result['depth'] = result['R']['mean']-result['H']['mean']
    return result


def measure(folder,waves):
    rows = {}
    for name,raw,rgb,row in frames(folder,waves):
        if name=='original':
            base, pre = rgb,raw
        row.update(rawChanged=np.any(raw!=pre,2).mean(),rawClip=int((raw[:,:,:3].max(2)==255).sum()))
        if name=='mask':
            row['gateAO'] = {}
            for region,(x,y,b,c) in REGIONS.items():
                patch=raw[int(y*1.48):int(c*1.48),int(x*1.48):int(b*1.48)]
                row['gateAO'][region]=np.percentile(patch[:,:,2][patch[:,:,1]<51],[10,50,90]).tolist()
            row['fillFraction']=(raw[:,:,0]>0).mean()
            row['openButFilled']=((raw[:,:,1]>=128)&(raw[:,:,0]>0)).mean()
        else:
            row.update(stats(rgb,base))
        rows[name]=row
    return rows


if __name__=='__main__':
    rows = measure(Path(sys.argv[1]).resolve(),sys.argv[2:])
    for n,r in rows.items():
        print(n, *(round(r[k][m],4) for k,m in [('H','mean'),('I','D'),('F','D'),('H','blue'),('F','blue')]) if 'H' in r else (r['fillFraction'],r['openButFilled']),r['rawChanged'],r.get('changed'))
