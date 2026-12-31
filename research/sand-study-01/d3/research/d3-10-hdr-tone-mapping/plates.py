"""Lossless crops, intermediate radiance distribution and highlight diagnostics."""
from pathlib import Path
import sys
from io import BytesIO
from tempfile import TemporaryDirectory
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from measure_hdr import CURVES, tone, Y, native, browser_inputs

DARK='#13191d'
GOLD='#ffca84'
TEXT='#e8eef1'
COLORS=['#98cffe','#ffb77b','#e6df81','#ec86a3','#ba9bff','#5de4c9','#dbbaff']
LABELS=['Original','Full probe','Reinhard','ACES fit','AgX','Soft knee','Probe .75']
FONT=ImageFont.truetype('DejaVuSans.ttf',17)
BOLD=ImageFont.truetype('DejaVuSans-Bold.ttf',21)


def label(im,x,y,text,color=TEXT,big=False):
    ImageDraw.Draw(im).text((x,y),text,fill=color,font=BOLD if big else FONT)


def comparison(root,out,tag):
    rows = [(label, name, tag+'.png') for name, label in zip(CURVES, LABELS)]
    if tag != 'high':
        rows.insert(0, ('Study 01', 'plain', 'byte.png'))
    title={'fixed':'Fixed exposure    /    0 EV','matched':'Matched mean brightness    /    one gain per method',
           'high':'Highlight stress    /    +2 EV after the lens'}[tag]
    im=Image.new('RGB',(1428,90+170*len(rows)),DARK)
    label(im,17,10,title,GOLD,True)
    tiles=[('Rim and hollow',454,240),('Focused grains',808,264),
           ('Defocused foreground',1030,865),('Bright bank',42,93)]
    for j,(caption,_,_) in enumerate(tiles):
        label(im,145+j*320,52,caption)
    for i,(name,job,file) in enumerate(rows):
        y=82+170*i
        label(im,12,y+65,name)
        with Image.open(native(root,job,file)) as f:
            for j,(_,x,z) in enumerate(tiles):
                im.paste(f.crop((x,z,x+312,z+162)),(145+j*320,y))
    im.save(out/(tag+'.webp'),lossless=True)


def graphs(root,out):
    im=Image.new('RGB',(1296,714),DARK)
    label(im,24,15,'Sunset exposure    /    neutral input through the display curve',GOLD,True)
    draw=ImageDraw.Draw(im)
    x=np.linspace(-10,6,1025)
    for pos in range(-10,7,2):
        u=82+72*(pos+10)
        draw.line((u,90,u,612),fill='#293742')
        label(im,u-10,621,str(pos))
    for i in range(6):
        v=612-i*102
        draw.line((82,v,1234,v),fill='#34404a')
        label(im,25,v-11,str(i*51))
    for i,name in enumerate(CURVES):
        y=tone(name,(2.**x[:,None])*np.ones(3)).clip(0,1)**(1/2.2)@Y
        points=list(zip(np.arange(len(x))*1.125+82,612-y*510))
        draw.line(points,fill=COLORS[i],width=3)
        label(im,69+i*170,53,LABELS[i],COLORS[i])
    label(im,410,666,'Input stops relative to 1.0    ·    vertical axis in 8-bit luma codes')
    im.save(out/'curves.webp',lossless=True)

    im=Image.new('RGB',(1250,826),DARK)
    label(im,17,12,'Where the byte target loses highlights',GOLD,True)
    label(im,20,54,'Study 01    /    native terrain crop before the lens')
    label(im,635,54,'Red    /    at least one channel exceeds 2.222')
    ref=np.load(native(root,'plain','float-raw.npy'))[:,:,:3]
    region=ref[240:542,660:1260]
    base=(255*(region/(1+region))**(1/2.2)).astype('uint8')
    im.paste(Image.fromarray(base),(20,84))
    mask=base//3
    mask[region.max(2)>1/.45]=[255,83,60]
    im.paste(Image.fromarray(mask),(635,84))
    draw=ImageDraw.Draw(im)
    label(im,20,408,'Peak channel per pixel    /    log count by stop',GOLD,True)
    bins=np.linspace(-10,4,141)
    table={}
    for i,(key,stage) in enumerate([('float','raw'),('byte','lens'),('linear','lens')]):
        a=np.load(native(root,'plain',key+'-'+stage+'.npy'))
        counts=np.histogram(np.log2(np.maximum(a[:,:,:3].max(2),2.**-10)),bins)[0]
        table[key]=counts.tolist()
        label(im,648+193*i,411,['Float terrain','Byte lens','Half lens'][i],COLORS[i])
        pts=[(85+8*j,746-44*np.log10(1+n)) for j,n in enumerate(counts)]
        draw.line(pts,fill=COLORS[i],width=3)
    for n in [0,2,4,6]:
        label(im,14,736-n*44,str(10**n))
    for t in range(-10,5,2):
        label(im,76+80*(t+10),755,str(t))
    label(im,414,788,'Stops relative to 1.0    ·    0.1 stop bins')
    im.save(out/'range.webp',lossless=True)
    (out/'histogram.json').write_text(json.dumps(dict(edges=bins.tolist(),counts=table)))


def render(root, out):
    _, frames = browser_inputs(root)
    for tag in ('fixed','matched','high'):
        comparison(root,out,tag)
    graphs(root,out)
    # WebGL controls use the browser's own artifacts, avoiding cross-driver differences.
    im=Image.new('RGB',(1240,804),DARK)
    label(im,16,12,'WebGL 2    /    same camera and lighting',GOLD,True)
    for j,title in enumerate(['Bright bank','Rim and hollow','Foreground']):
        label(im,224+336*j,52,title)
    for i,(caption,key) in enumerate([
            ('Study 01','baseline'), ('Shipped probe','D3-10'),
            ('Verified half  1.0','probe'), ('Verified half  0.75','supported')]):
        y=82+178*i
        label(im,14,y+72,caption)
        with Image.open(BytesIO(frames[key])) as f:
            for j,(x,z) in enumerate([(32,93),(444,240),(1010,860)]):
                im.paste(f.crop((x,z,x+328,z+170)),(224+j*336,y))
    im.save(out/'web.webp',lossless=True)
    with Image.open(BytesIO(frames['supported'])) as final:
        final.convert('RGB').save(out/'sunset.webp',lossless=True)


if __name__=='__main__':
    root,out=map(Path,sys.argv[1:3])
    out.mkdir(exist_ok=True,parents=True)
    # Publish only after all inputs, including the last crop, passed verification.
    with TemporaryDirectory(dir=out) as tmp:
        render(root, Path(tmp))
        for file in Path(tmp).iterdir():
            file.replace(out/file.name)
