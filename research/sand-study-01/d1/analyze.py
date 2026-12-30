"""Compare saved trials without rendering again. All cost reductions use paired rounds."""
import argparse
import csv
import json
from pathlib import Path
import re
from statistics import median

import numpy as np
from PIL import Image

from probe import HERE, digest

COSTS=('cpu_ms','wall_ms','peak_tree_rss_mib')
PHASES=('initial','focus_median','sequence')

def sequence(row):
    # One start and every focus measurement. Exclude untimed capture and automation gaps.
    parts=[row['initial'],*row['focus']]
    return {key:round((max if key=='peak_tree_rss_mib' else sum)(p[key] for p in parts), 2)
            for key in COSTS}

def delta(b, x):
    """Positive means lower cost than the paired control."""
    if b<=0:
        raise ValueError("Missing or zero control cost")
    return 100*(b-x)/b

def pixels(a, b):
    # Read-only comparison of rendered frames. Equal encoded bytes imply equal pixels.
    if a.read_bytes()==b.read_bytes():
        return dict(changed_pixels=0,mae=0.0,rmse=0.0,max_error=0)
    with Image.open(a) as base, Image.open(b) as trial:
        if base.size!=trial.size or base.size!=(2048,1152):
            raise ValueError('Size mismatch')
        x=np.asarray(base.convert('RGBA'),dtype=np.int16)
        y=np.asarray(trial.convert('RGBA'),dtype=np.int16)
        if not np.array_equal(x[:,:,3],y[:,:,3]):
            raise ValueError('Opacity changed')
        diff=np.abs(x[:,:,:3]-y[:,:,:3])
        return dict(changed_pixels=int(np.any(diff,axis=-1).sum()),
                    mae=round(float(diff.mean()),5),
                    rmse=round(float(np.sqrt(np.mean(np.square(diff,dtype=np.float64)))),5),
                    max_error=int(diff.max()))

def summarize(rows, plan):
    """Median absolute cost and median within-round percentage are distinct estimators."""
    stats={}
    for case in [{'name':'baseline'}]+plan['cases']:
        name=case['name']
        group=sorted([s for s in rows if s['name']==name],key=lambda r:r['round'])
        if [s['round'] for s in group]!=list(range(1,plan['rounds']+1)):
            raise ValueError('Incomplete or duplicate rounds: '+name)
        result={}
        stats[name]=result
        for phase in PHASES:
            result[phase]={}
            for k in COSTS:
                vals=[s[phase][k] for s in group]
                gains=[s['gain'][phase][k] for s in group]
                result[phase][k]={'median':median(vals),'range':[min(vals),max(vals)],
                                  'paired_gain_pct':round(median(gains),3),
                                  'paired_range_pct':[round(min(gains),3),round(max(gains),3)],
                                  'wins':sum(g>0 for g in gains)}
        frames=[x for row in group for x in row['images'].values()]
        result.update(exact=sum(i['changed_pixels']==0 for i in frames),frames=len(frames),
                      worst_mae=max(i['mae'] for i in frames),worst_rmse=max(i['rmse'] for i in frames),
                      max_error=max(i['max_error'] for i in frames))
        if name=='baseline':
            continue
        target=case['target']
        cpu=result[target]['cpu_ms']
        result['target']=target
        if len(group)<3:
            status='exploratory only'
        elif cpu['wins']==len(group) and cpu['paired_gain_pct']>=plan['minimum_cpu_gain_pct']:
            status='lower CPU'
        elif cpu['wins']==0 and cpu['paired_gain_pct']<=-plan['minimum_cpu_gain_pct']:
            status='higher CPU'
        else:
            status='inconclusive'
        result['signal']=status
        result['output']='exact' if result['exact']==result['frames'] else 'changed'
    return stats

def work(row,spec):
    console='\n'.join(row['console'])
    match=re.search(r'triangles (\d+) output (\d+) (\d+)',console)
    if not match:
        raise ValueError('Missing terrain statistics')
    triangles,w,h=map(int,match.groups())
    if (w,h)!=(2048,1152) or (row['device']['width'],row['device']['height'])!=(w,h):
        raise ValueError('Output size changed')
    scale=spec['value'] if spec['method']=='scale' else 1.48
    taps=spec['value'] if spec['method']=='samples' else 52
    return dict(submitted_triangles=triangles,tiles=triangles//32768,
                nominal_target_px=int(scale*w)*int(scale*h),nominal_focus_fetches=w*h*(taps+1))

def analyze(root):
    meta=json.loads((root/'manifest.json').read_text())
    plan=meta['plan']
    specs={s['name']:s for s in plan['cases']}
    specs['baseline']={'method':'baseline'}
    rows=[]
    for r,name in meta['queue']:
        folder=root/f'r{r}-{name}'
        control=root/f'r{r}-baseline'
        row=json.loads((folder/'run.json').read_text())
        b=json.loads((control/'run.json').read_text())
        for q,key in [(row,name),(b,'baseline')]:
            if (q['positions']!=plan['positions'] or q['html_sha256']!=meta['html'][key] or q['errors']
                 or q['device']!=b['device'] or q['browser']!=b['browser']):
                raise ValueError('Invalid pair')
        row.update(round=r,name=name,work=work(row,specs[name]))
        row['sequence']=sequence(row)
        b['sequence']=sequence(b)
        row['gain']={p:{k:delta(b[p][k],row[p][k]) for k in COSTS} for p in PHASES}
        row['images']={}
        if set(row['output'])!=set(b['output']):
            raise ValueError('Frame set mismatch')
        for key in row['output']:
            a=control/(key+'.png')
            f=folder/(key+'.png')
            if digest(a.read_bytes())!=b['output'][key] or digest(f.read_bytes())!=row['output'][key]:
                raise ValueError(f'Damaged capture at {folder}')
            row['images'][key]=pixels(a,f)
        rows.append(row)
    summary=summarize(rows,plan)
    results={'manifest':meta,'summary':summary,'trials':rows}
    (root/'results.json').write_text(json.dumps(results,indent=2)+'\n')
    with (root/'trials.csv').open('w',newline='') as file:
        fields=['round','name','phase',*COSTS,*[k+'_gain_pct' for k in COSTS],*rows[0]['work'],
                'exact_frames','frames','worst_rgb_mae']
        writer=csv.DictWriter(file,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        for row in rows:
            for p in PHASES:
                imgs=[v for key,v in row['images'].items() if p=='sequence' or (key=='initial')==(p=='initial')]
                writer.writerow(dict(round=row['round'],name=row['name'],phase=p,
                    **{k:row[p][k] for k in COSTS},**{k+'_gain_pct':round(row['gain'][p][k],3) for k in COSTS},
                    **row['work'],exact_frames=sum(v['changed_pixels']==0 for v in imgs),
                    frames=len(imgs),worst_rgb_mae=max(v['mae'] for v in imgs)))
    from report import write_report
    write_report(results,root)
    return results

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path,nargs='?',default=HERE/'runs')
    analyze(parser.parse_args().root)
