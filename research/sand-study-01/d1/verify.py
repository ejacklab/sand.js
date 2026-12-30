"""Audit the archived measurements and rebuild the summary without starting Chromium."""
import argparse
import json
from pathlib import Path
from statistics import median

from analyze import COSTS, PHASES, delta, summarize, work, sequence
from probe import HERE, baseline, digest
from variants import variant
from workflow import validate, schedule

def check(ok,why):
    if not ok:
        raise ValueError(why)

def verify(data):
    meta=data['manifest']
    plan=meta['plan']
    specs=validate(plan)
    trials=data['trials']
    expected_queue=[list(pair) for pair in schedule(list(specs),plan['rounds'])]
    check(expected_queue==meta['queue']==[[r['round'],r['name']] for r in trials],'Unexpected trial order')
    source=baseline()
    check({k:digest(variant(source,s).encode()) for k,s in specs.items()}==meta['html'],'Variant source changed')
    check(digest((HERE/'probe.py').read_bytes().replace(b'\r\n', b'\n'))==meta['probe'],'Probe changed')
    for r in trials:
        name=r['name']
        check(r['html_sha256']==meta['html'][name] and not r['errors'],'Run or input error')
        check(r['work']==work(r,specs[name]),'Unexpected submitted work')
        for field in ('device','flags','platform','arch','browser','python','playwright'):
            check(r[field]==trials[0][field],'Mixed '+field)
        check(r['positions']==plan['positions'] and len(r['focus'])==len(r['positions']),'Focus count mismatch')
        check(sequence(r)==r['sequence'],'Incorrect session total')
        for k in COSTS:
            check(median(p[k] for p in r['focus'])==r['focus_median'][k], 'Invalid focus median')
        b=next(x for x in trials if x['round']==r['round'] and x['name']=='baseline')
        for phase in PHASES:
            for k in COSTS:
                check(r['gain'][phase][k]==delta(b[phase][k],r[phase][k]),'Invalid paired gain')
        check(set(b['output'])==set(r['images'])==set(r['output'])=={'initial',*(f'focus{i}' for i in range(len(r['positions'])))},'Missing frame')
        for frame,sha in r['output'].items():
            image=r['images'][frame]
            check(image['changed_pixels']>=0 and image['changed_pixels']<=2048*1152,'Invalid pixel count')
            if b['output'][frame]==sha:
                check(not any(image.values()),'Identical captures must have zero difference')
    check(summarize(trials,plan)==data['summary'],'Unexpected summary')
    print(f"Verified {len(trials)} trial records. Pixel differences for unequal hashes need original captures to remeasure.")

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('results',nargs='?',type=Path,default=HERE/'evidence/results.json')
    verify(json.loads(parser.parse_args().results.read_text()))
