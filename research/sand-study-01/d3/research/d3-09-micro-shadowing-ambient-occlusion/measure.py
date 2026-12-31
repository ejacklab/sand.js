"""Published frame evidence and matched native crops. Run after the three SRR waves."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import build
from capture import sha
from visibility import SCENES

Y = np.array([.2126,.7152,.0722],np.float32)
BOX = dict(lit=(1360,295,1710,500),well=(550,370,650,418),rim=(750,250,850,290),far=(1090,48,1330,168),
           middle=(590,360,830,480),near=(900,865,1140,985),glint=(1545,372,1569,396))
LABEL = dict(graded='Grid 8 · grade',gradeOnly='Grade only',noHeight='No height gain',original='Original',probe='Diagonal probe',slopes='A · Slopes',horizon='B · Horizon',
             rays='C · Rays',dense='Dense 8',short='Short 8',lattice='Grid 8',fan='Fan 16',
             half='Grid 8 · half',separate='Grid 8 · sky only',noAO='No AO',noValley='No valley',
             noHollow='No hollow',openSun='No horizons',noSunAO='No direct AO',noSkyAO='No sky AO',
             low='Low only',high='High only',noGain='No gain')


def load(p):
    return json.loads(p.read_text())


def write(p,data):
    p.write_text(json.dumps(data,indent=1,allow_nan=False,default=float)+'\n')


def area(a,key):
    x,y,r,b = BOX[key]
    return a[y:b,x:r]


def stats(y):
    def patch(v):
        return dict(mean=v.mean(),detail=(np.abs(np.diff(v,axis=0)).mean()+np.abs(np.diff(v,axis=1)).mean())/2,
                    sd=v.std(),peak=v.max())
    return dict(mean=y.mean(),black=(y<=5).mean(),contrast=area(y,'rim').mean()-area(y,'well').mean(),
                **{k:patch(area(y,k)) for k in BOX})


def images(folder,phase):
    return np.array(Image.open(folder/(phase+'.png')).convert('RGB'))


def gain(rgb,target):
    y = rgb@Y
    scale = float(target/y.mean())
    for _ in range(3):
        out = np.minimum(rgb*scale,255)
        scale *= float(target/(out@Y).mean())
    return out


def frames(root,index,out):
    data = {}
    for phase in ('focus','sharp'):
        base = images(root/index['original'],phase)
        target = (base@Y).mean()
        for name,d in index.items():
            path = root/d
            record = data.setdefault(name,load(path/'draw.json'))
            rgb = images(path,phase)
            delta = abs(rgb.astype(np.int16)-base)
            match = gain(rgb,target)
            src = (path/'study.js').read_text()
            if src!=build.make(name):
                raise ValueError('Study changed '+name)
            record['source'] = sha(src.encode())
            record['lines'] = len([s for s in src.splitlines() if s.strip() and not s.strip().startswith('//')])
            record[phase] = dict(raw=stats(rgb@Y),matched=stats(match@Y),mae=delta.mean(),
                                 change95=np.quantile(delta,.95),max=delta.max(),matched_mae=abs(match-base).mean(),
                                 hash=sha((path/(phase+'.png')).read_bytes()))
            if phase=='focus':
                record['map'] = sha((path/'map.png').read_bytes())
                if name=='original':
                    original = np.array(Image.open(build.D3.parent/'Sand-Study-01.png').convert('RGB'))
                    record['public_mae'] = abs(rgb.astype(np.int16)-original).mean()
    write(out/'frames.json',data)
    return data


def summary(path,out):
    d = load(path/'visibility.json')
    result = {}
    for name,m in d['real']['methods'].items():
        if name.startswith('range'):
            continue
        rows = {}
        for scene in SCENES:
            cases = d[scene]
            errors = np.array([r['methods'][name]['center']-r['reference'] for r in cases])
            rows[scene] = dict(center=np.mean([r['methods'][name]['center'] for r in cases]),
                               reference=np.mean([r['reference'] for r in cases]),center_mae=abs(errors).mean(),
                               mae=np.mean([r['methods'][name]['mae'] for r in cases]),
                               rotation=np.ptp([r['methods'][name]['bias'] for r in cases]),
                               worst_center=abs(errors).max())
        result[name] = dict(scenes=rows,mae=np.mean([v['mae'] for v in rows.values()]),
                            rotation=max(v['rotation'] for v in rows.values()),
                            **{k:d[k]['methods'][name] for k in ('real','realEdge','convergence')})
    result['ranges'] = {k:d['real']['methods'][k] for k in ('range6','range96')}
    result['equivalence'] = max(float(abs(a['lattice']-a['dense']).max()) for a in
                                (np.load(p) for p in path.glob('*.npz')))
    write(out/'sky.json',result)
    write(out/'rotations.json',{k:[dict(angle=i*15,truth=r['reference'],
                                  estimates={m:s['center'] for m,s in r['methods'].items()},
                                  bias={m:s['bias'] for m,s in r['methods'].items()}) for i,r in enumerate(d[k])]
                                 for k in SCENES})


def plate(out,title,note,headers,rows):
    w,h = rows[0][1][0].size
    sheet = Image.new('RGB',(176+(w+9)*len(headers),105+(h+9)*len(rows)),'#171c22')
    draw = ImageDraw.Draw(sheet)
    def label(x,y,text,size=15,bold=False):
        font = ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
        draw.text((x,y),text,font=font,fill='#ffca89' if bold else '#e3ebf1')
    label(14,9,title,21,True)
    label(15,43,note,14)
    for j,s in enumerate(headers):
        label(172+j*(w+9),73,s,14,True)
    for i,(key,panels) in enumerate(rows):
        y = 101+i*(h+9)
        label(14,y+h//2-10,LABEL[key])
        for j,image in enumerate(panels):
            sheet.paste(image,(172+j*(w+9),y))
    sheet.save(out,lossless=True,method=4)


def gallery(root,index,out):
    def frame(n,p='focus'):
        return images(root/index[n],p)
    target = (frame('original')@Y).mean()
    for key,names in [('first',['original','probe','slopes','horizon','rays','lattice','fan']),
                      ('controls',['original','openSun','noValley','noHollow','noSkyAO','noSunAO','noHeight','noGain','noAO']),
                      ('choice',['original','short','half','lattice','separate','graded','gradeOnly'])]:
        rows = []
        for n in names:
            f = frame(n)
            panels = [area(a,'middle') for a in (frame(n,'sharp'),f,gain(f,target))]
            rows.append((n,[Image.fromarray(np.rint(v).astype('uint8')) for v in panels]))
        plate(out/(key+'.webp'),'Study 01    /    Follow the rim into the hollow',
              'Native pixels    ·    same coordinates    ·    last column matches whole-frame displayed luma',
              ['Without blur','Original focus','Matched brightness'],rows)
    rows = []
    for n in ('original','probe','slopes','horizon','rays','lattice','fan'):
        y,x = 1340,1010
        def tile(name):
            return np.array(Image.open(root/index[name]/'map.png'),int)[y:y+126,x:x+240]
        a = tile(n)
        diff = np.clip(128+2*(a-tile('original')),0,255).astype('uint8')
        rows.append((n,[Image.fromarray(a.astype('uint8')),Image.fromarray(diff),
                        Image.fromarray(area(frame(n),'far')),Image.fromarray(area(frame(n),'near'))]))
    plate(out/'distance.webp','Study 01    /    Visibility and distance',
          'Left pair shows the packed map at one pixel per cell. Lighter difference means more light. Right pair uses the original focus.',
          ['Packed blue','128 + 2 × change','Far grains','Near grains'],rows)
    for n in ('original','lattice','graded','fan'):
        Image.fromarray(frame(n)).resize((1024,576),Image.Resampling.LANCZOS).save(out/(n+'.webp'),lossless=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('state','grid','out'):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    index = load(args.state/'all.json')
    summary(args.grid,args.out)
    frames(args.state,index,args.out)
    gallery(args.state,index,args.out)
