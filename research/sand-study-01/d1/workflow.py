"""Sequential, paired D1 benchmark. Run from anywhere with Python 3.10+."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re

from probe import HERE, baseline, digest, run
from variants import variant

def validate(plan):
    if type(plan['rounds']) is not int or plan['rounds']<1:
        raise ValueError('rounds must be a positive integer')
    if not plan['positions'] or not all(0<=y<=1 for y in plan['positions']):
        raise ValueError('Provide at least one focus position in [0,1]')
    if not 0<=plan['minimum_cpu_gain_pct']<100:
        raise ValueError('Invalid CPU margin')
    cases={'baseline':{'method':'baseline','name':'baseline'}}
    if not plan['cases']:
        raise ValueError('Empty queue')
    for s in plan['cases']:
        if not re.fullmatch('[a-z][a-z0-9_-]*',s['name']) or s['name'] in cases:
            raise ValueError('Each trial needs a unique safe name')
        if s['target'] not in ('initial','focus_median') or s['method']=='baseline':
            raise ValueError('Invalid trial or target phase')
        cases[s['name']]=s
    return cases

def schedule(names, rounds):
    # Rotate pairs of rounds, reversing every other round to reduce order effects.
    for i in range(rounds):
        offset=((i//2)*max(1,len(names)//2))%len(names)
        order=names[offset:]+names[:offset]
        if i%2:
            order.reverse()
        for n in order:
            yield i+1,n

def check_run(folder, html, positions):
    row=json.loads((folder/'run.json').read_text())
    if (row['html_sha256']!=digest(html.encode()) or row['positions']!=positions
        or row['errors'] or len(row['focus'])!=len(positions)
        or set(row['output'])!={'initial',*(f'focus{i}' for i in range(len(positions)))}):
        raise ValueError(f'Stale or invalid measurements in {folder}')
    for frame,sha in row['output'].items():
        if digest((folder/(frame+'.png')).read_bytes())!=sha:
            raise ValueError('Frame integrity failed: '+str(folder/frame))
    return row

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plan',type=Path,default=HERE/'plan.json')
    p.add_argument('--out',type=Path,default=HERE/'runs')
    p.add_argument('--chromium',default=os.getenv('CHROMIUM'))
    p.add_argument('--resume',action='store_true')
    p.add_argument('--export',action='store_true',help='Write standalone candidate HTML only')
    p.add_argument('--dry-run',action='store_true')
    a=p.parse_args()
    plan=json.loads(a.plan.read_text())
    cases=validate(plan)
    source=baseline()
    html={key:variant(source,spec) for key,spec in cases.items()}
    if len(set(html.values()))!=len(html):
        raise ValueError('Duplicate variants')
    queue=list(schedule(list(cases),plan['rounds']))
    if a.dry_run:
        print(queue)
        return
    if a.export:
        a.out.mkdir(parents=True,exist_ok=True)
        for k,s in html.items():
            with (a.out/(k+'.html')).open('x',encoding='utf-8',newline='') as f:
                f.write(s)
        return
    if a.out.exists() and not a.resume:
        raise FileExistsError('Use --resume or choose a fresh --out directory')
    a.out.mkdir(parents=True,exist_ok=True)
    identity=dict(plan=plan,html={k:digest(s.encode()) for k,s in html.items()},
                  probe=digest((HERE/'probe.py').read_bytes()),queue=[list(q) for q in queue])
    meta=a.out/'manifest.json'
    if meta.exists() and json.loads(meta.read_text())!=identity:
        raise ValueError('Plan, probe or inputs changed. Choose a new output folder.')
    meta.write_text(json.dumps(identity,indent=2)+'\n')
    environment=None
    for r,name in queue:
        folder=a.out/f'r{r}-{name}'
        if not (folder/'run.json').exists():
            if folder.exists():
                folder.rename(folder.with_name(folder.name+'-partial-'+datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')))
            print(f'Round {r} / {name}',flush=True)
            run(html[name],folder,plan['positions'],a.chromium)
        else:
            print('Check saved trial',folder,flush=True)
        row=check_run(folder,html[name],plan['positions'])
        current=[row[k] for k in ('browser','device','flags','platform','arch','playwright','python')]
        if environment is None:
            environment=current
        if current!=environment:
            raise RuntimeError('Mixed environments. Use a fresh output directory.')
    from analyze import analyze
    analyze(a.out)

if __name__=='__main__':
    main()
