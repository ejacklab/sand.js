"""Write a portable Markdown report and an offline phase/metric viewer."""
from pathlib import Path
import json
import argparse
from statistics import median

DESCRIPTIONS={'baseline':'Original','cull':'Skip invisible tiles',
              'scale':'Internal scale','samples':'Blur taps'}
LABELS={'initial':'First render','focus_median':'Refocus','sequence':'First render plus all focus changes'}
COST={'cpu_ms':'CPU seconds','wall_ms':'Elapsed seconds','peak_tree_rss_mib':'Peak tree RSS (MiB)'}

def label(spec):
    value=spec.get('value')
    return DESCRIPTIONS[spec['method']]+(f' · {value}' if value is not None else '')

def write_report(data,root):
    plan=data['manifest']['plan']
    stats=data['summary']
    trials=data['trials']
    n=plan['rounds']
    tags={'baseline':'Original',**{s['name']:label(s) for s in plan['cases']}}
    env=trials[0]
    reference=[t for t in trials if t['name']=='baseline']
    stable=all(t['output']==reference[0]['output'] for t in reference)
    match=sum(t['output']['initial']=='87082f648c85a6d7f7cbb000a40d4e177685457ec3d4e0ee841c6cd0bcb74277' for t in reference)
    out=['# Sand Study 01 · Computation results','',
         f"{len(trials)} browser launches across {n} rounds. Each launch rendered the original focus and {len(plan['positions'])} additional positions at 2048 × 1152.",
         '',f"Chromium {env['browser']} · Three.js r{env['device']['revision']} · {env['device']['renderer']}",'',
         f"Baseline PNG matches to the saved Study 01 render: {match}/{n}. All baseline captures stable across rounds: {'yes' if stable else 'no'}.",
         '', '## Decision by target phase','',
         '| Trial | Target | CPU result | Median paired saving | CPU wins | Exact frames | Worst mean absolute RGB error / 255 |',
         '| --- | --- | --- | ---: | ---: | ---: | ---: |']
    for name,s in stats.items():
        if name=='baseline':
            continue
        cost=s[s['target']]['cpu_ms']
        out.append(f"| {name} | {LABELS[s['target']]} | {s['signal']} · {s['output']} | {cost['paired_gain_pct']:+.1f}% | {cost['wins']}/{n} | {s['exact']}/{s['frames']} | {s['worst_mae']:.3f} |")
    out+=['',f"Lower CPU requires at least three rounds, a gain in every paired round and a median saving of at least {plan['minimum_cpu_gain_pct']}%. This is a screening rule. Exact means all RGBA pixels match. A difference does not establish whether people can see it.",'']
    if not stable:
        out+=['**Baseline captures changed across runs. Check environment stability before interpreting visual changes.**','']
    for phase,title in LABELS.items():
        out+=['## '+title,'',
              '| Trial | Median CPU s | Paired CPU saving by round | Median elapsed s | Paired elapsed saving | Median peak RSS MiB |',
              '| --- | ---: | --- | ---: | ---: | ---: |']
        for name,s in stats.items():
            v=s[phase]
            gains=', '.join(f"{t['gain'][phase]['cpu_ms']:+.1f}%" for t in trials if t['name']==name)
            wall=f"{v['wall_ms']['paired_gain_pct']:+.1f}%"
            if name=='baseline':
                gains=wall='—'
            out.append(f"| {name} | {v['cpu_ms']['median']/1000:.2f} | {gains} | {v['wall_ms']['median']/1000:.2f} | {wall} | {v['peak_tree_rss_mib']['median']:.1f} |")
        out+=['']
    out+=['## Work per view','',
          '| Trial | Change | Submitted tiles | Terrain triangles | Internal pixels¹ | Focus texture lookups¹ |',
          '| --- | --- | ---: | ---: | ---: | ---: |']
    for name in tags:
        w=next(t['work'] for t in trials if t['name']==name)
        out.append(f"| {name} | {tags[name]} | {w['tiles']} | {w['submitted_triangles']:,} | {w['nominal_target_px']:,} | {w['nominal_focus_fetches']:,} |")
    out+=['','¹ Calculated from scale, output dimensions and shader taps. Assumes the target fits the texture limit. Includes one depth lookup per pixel. These are nominal workloads, not hardware counters.',
          '', 'Savings are 100 × (baseline − trial) / baseline, paired within each round. Positive values mean less work or time. Absolute medians are reported separately. Refocus uses the median across positions within each launch. The combined workload sums timed phases and takes the largest measured RSS. It excludes PNG capture and pauses. CPU seconds sum across processes and cores. RSS includes shared memory and is approximate. Software rendering cannot establish device GPU time or energy savings.',
          '','[Trial table](trials.csv) · [Full results and settings](results.json)','']
    (root/'summary.md').write_text('\n'.join(out),encoding='utf8')
    payload={'cases':tags,'plan':plan,'stable':stable,'summary':stats,'match':match,
             'browser':env['browser'],'renderer':env['device']['renderer'],'trials':[
                 {k:t[k] for k in ('name','round','initial','focus_median','sequence','focus','work','gain','images')}
                 for t in trials]}
    template=(Path(__file__).with_name('viewer.html')).read_text(encoding='utf8')
    (root/'D1-Sand-Study.html').write_text(template.replace('/*RESULTS*/',json.dumps(payload).replace('<','\\u003c')),encoding='utf8')
    print('Report written to',root)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    folder=parser.parse_args().root
    write_report(json.loads((folder/'results.json').read_text()),folder)
