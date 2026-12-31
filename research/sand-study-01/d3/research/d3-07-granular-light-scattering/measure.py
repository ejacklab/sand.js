"""Read verified SRR images, preserving the unmodified 8-bit display codes."""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from capture_helper import read, path_for

root,out = map(Path,sys.argv[1:3])
out.mkdir(exist_ok=True)
modes = ['off','probe','inside','bounce','walk','dense']
center = np.s_[396:756,664:1384]
Y = np.array([.2126,.7152,.0722],dtype='f')
def avg(x):
    return round(float(x.mean()),6)

def stats(a,b):
    y=a@Y
    diff=a[center]-b[center]
    dy=diff@Y
    return dict(mean=avg(y[center]),shift=avg(dy),rms=round(float(np.sqrt(
        np.mean(np.diff(y[center],axis=1)**2))),6),mae=avg(abs(diff)),
        residual=avg(abs(dy-dy.mean())),rim=avg(y[245:285,515:770]),
        hollow=avg(y[350:400,515:770]),clip_pct=100*avg((a[center]==255).any(axis=2)))

def plate(title,columns,rows,filename):
    w,h=360,170
    im=Image.new('RGB',(144+len(columns)*(w+6),72+len(rows)*(h+6)), '#18191d')
    draw=ImageDraw.Draw(im)
    font=ImageFont.truetype('DejaVuSans.ttf',17)
    draw.text((14,9),title,font=font,fill='#efc68d')
    for j,(label,_,_,_) in enumerate(columns):
        draw.text((145+j*(w+6),41),label,font=font)
    for i,m in enumerate(rows):
        y=67+i*(h+6)
        draw.text((14,y+72),m,font=font)
        for j,(_,tag,x,z) in enumerate(columns):
            cut=np.s_[z:z+h,x:x+w]
            a=read(root,m,tag)[cut]
            if j==len(columns)-1:
                a=np.clip(128+8*(a-read(root,'off',tag)[cut]),0,255)
            im.paste(Image.fromarray(a.astype('uint8')),(144+j*(w+6),y))
    im.save(out/filename,lossless=True)

records={}
for m in modes:
    row=json.loads((path_for(root,m)/'stats.json').read_text())
    for key,frame in row['frames'].items():
        a,b=read(root,m,key),read(root,'off',key.removesuffix('50'))
        frame.update(stats(a,b))
    records[m]=row
browser={}
for m,stem in [('off','baseline'),('probe','D3-07')]:
    p,=(root/'browser').glob(stem+'-*.png')
    import hashlib
    browser[m]=dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                    native_mae=avg(abs(read(root,m,'study')-np.array(Image.open(p).convert('RGB')))))
(out/'frames.json').write_text(json.dumps(dict(browser=browser,runs=records),indent=2))
plate('Study 01   /   Full strength      ·      Native crops      ·      Gray = unchanged',
      [('Close   1100','near',844,491),('Middle   5400','mid',844,491),
       ('Distant   10800','far',844,491),('Close difference ×8','near',844,491)],modes,'views.webp')
plate('Original focus   /   Rim above the hollow     ·     Half and full strengths',
      [('Half','study50',440,236),('Full','study',440,236),('Full difference ×8','study',440,236)],
      modes,'strength.webp')
if len(sys.argv)>3:
    sys.exit()
pairs={}
delta=read(root,'dense','study')-read(root,'off','study')
for e in ['pbr','geometry','glints','ao','sky']:
    a,b=[read(root,m+'-'+e,'study') for m in ('dense','off')]
    diff=abs(a-b-delta)
    pairs[e]=dict(effect_mae=avg(abs(a-b)),response_difference=avg(diff),
                  maximum=int(diff.max()),above_8=int((diff.max(axis=2)>8).sum()),
                  hashes=[hashlib.sha256(v.astype('uint8').tobytes()).hexdigest() for v in (a,b)])
(out/'pairs.json').write_text(json.dumps(pairs,indent=2))
