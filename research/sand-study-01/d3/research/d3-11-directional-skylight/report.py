"""Rebuild metrics, panels or the report independently from checked inputs."""
from io import BytesIO
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
from measure import WAVES, frames, measure, sha

ORDER = list(WAVES)
NATIVE = [(500,330,775,430),(515,227,790,327),(1300,250,1575,350),
          (900,940,1175,1040)]


def metrics(folder):
    rows = measure(folder,ORDER)
    base = rows['original']
    for name,row in rows.items():
        if name=='mask':
            continue
        for k in ('I','F','lip','blur'):
            row[k]['percent']=100*(row[k]['D']/base[k]['D']-1)
        row['gainAdvantage']=100*((1+row['I']['percent']/100)*base['H']['mean']/row['H']['mean']-1)
        row['screens'] = dict(lift=2<=row['H']['mean']-base['H']['mean']<=6.5,
            detail=row['I']['percent']>=5,depth=row['depth']>=.94*base['depth'],
            color=row['H']['blue']-base['H']['blue']<=3 and abs(row['F']['blue']-base['F']['blue'])<=2,
            protected=all(abs(row[k]['percent'])<=2 for k in ('F','lip','blur')),
            highlights=row['ceiling']<=base['ceiling'] and row['retained']>=.99,
            gain=row['gainAdvantage']>=2)
    for n,other in [('balanced','matched'),('soft','softMatch'),('valley','valleyMatch')]:
        a,b=rows[n],rows[other]
        advantage=100*(a['I']['D']/b['I']['D']*b['H']['mean']/a['H']['mean']-1)
        a['matchedAdvantage']=advantage
        a['screens']['matched']=abs(a['H']['mean']-b['H']['mean'])<=.5 and advantage>=2
    return rows


def encode(im):
    b=BytesIO()
    im.save(b,'WEBP',lossless=True,method=3)
    if not np.array_equal(np.asarray(im),np.asarray(Image.open(BytesIO(b.getvalue())))):
        raise ValueError('Lossy output')
    return b.getvalue()


def panels(folder):
    out={}
    n=sum(len(WAVES[w])-1 for w in ORDER)
    plate=Image.new('RGB',(1240,n*102),'#17181b')
    draw=ImageDraw.Draw(plate)
    index=0
    for name,raw,rgb,_ in frames(folder,ORDER):
        if name=='mask':
            out['mask.webp']=encode(Image.fromarray(raw[460:760,700:1300,:3]))
            continue
        if name=='original':
            base=rgb
        im=Image.fromarray(rgb)
        if name in ('pilot','balanced','valley','valleyMatch','soft','softMatch','gradient'):
            out[name+'.webp']=encode(im)
        draw.text((8,index*102+40),name,fill='white')
        for col,box in enumerate(NATIVE):
            plate.paste(im.crop(box),(120+col*278,index*102))
        index+=1
        if name in ('pilot','valley','valleyMatch','soft','softMatch','gradient','horizon'):
            diff=np.clip(128+8*(rgb.astype('int16')-base),0,255).astype('uint8')
            out[name+'-delta.webp']=encode(Image.fromarray(diff).resize((768,432),Image.Resampling.BOX))
    out['crops.webp']=encode(plate)
    return out


def publish(folder,dest,mode):
    data={}
    if mode in ('measure','report'):
        rows=metrics(folder)
        data['metrics.json']=(json.dumps(rows,indent=2,allow_nan=False,default=lambda x:x.item())+'\n').encode()
    if mode in ('panels','report'):
        data.update(panels(folder))
    if mode=='report':
        for sub,key,waves in [('', 'initial.json', ORDER[:4]),('second','final.json',ORDER[4:])]:
            timing=(folder/sub/'timings.json').read_bytes()
            obj=json.loads(timing)
            expected={n for w in waves for n in WAVES[w]}-{'mask'}
            if set(obj['draws'])!=expected:
                raise ValueError('Timing cases')
            for n,r in obj['draws'].items():
                if any(obj[k]!=rows[n][k] for k in ('scene','driver')) or r['shader']!=rows[n]['shader']:
                    raise ValueError('Timing source')
                for k in ('wall','cpu'):
                    if len(r[k])!=4 or not all(np.isfinite(t) and t>0 for t in r[k]):
                        raise ValueError('Timing samples')
            data[key]=timing
        lines=['# Verified display measurements','',
               '|Model|H|I detail %|Field %|Depth|H blue−red|Changed %|Above gain %|Failed screens|',
               '|---|---:|---:|---:|---:|---:|---:|---:|---|']
        for name,r in rows.items():
            if name=='mask':
                continue
            failed=', '.join(k for k,v in r['screens'].items() if not v)
            lines.append(f"|{name}|{r['H']['mean']:.3f}|{r['I']['percent']:+.2f}|{r['F']['percent']:+.2f}|"
                         f"{r['depth']:.2f}|{r['H']['blue']:.2f}|{100*r['changed']:.2f}|{r['gainAdvantage']:+.2f}|{failed or 'None'}|")
        data['RESULTS.md']=('\n'.join(lines)+'\n').encode()
        data['hashes.json']=json.dumps({p:sha(b) for p,b in data.items()},indent=2).encode()
    if not data:
        raise ValueError(mode)
    dest.mkdir(exist_ok=True,parents=True)
    for p,b in data.items():
        (dest/p).write_bytes(b)


if __name__=='__main__':
    publish(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),sys.argv[3])
