"""Masked cap, seen in plan. Positive x faces the observer in the backlight test."""
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from render import kernel


def cap(radius, height, side, material):
    z,x=np.mgrid[-8:9,-8:9]
    d=np.maximum(0,1-(x/radius)**2-(z/radius)**2)
    h=(height*(.76*np.sqrt(d)+.24*d)).astype('f')
    mask=d>0
    lit=mask & (side*x>0)
    tint=np.zeros((17,17,4),np.uint8)
    tint[:,:,:3]=[175,140,255]
    tint[:,:,3]=97*lit
    args=[17,17,1,h.flatten().tolist(),tint.flatten().tolist(),mask.astype(int).flatten().tolist(),
          'inside',material,[side*.96,.28,0]]
    js=kernel()+'\nconsole.log(JSON.stringify(Array.from(transport(...'+json.dumps(args)+'))));'
    flux=np.array(json.loads(subprocess.check_output(['node','-'],input=js.encode()))).reshape(17,17,4)
    nz,nx=np.gradient(-h)
    dot=(nx*.96*side+.28)/np.sqrt(1+nx**2+nz**2)
    warm=140/255-.5
    base=np.array([1+.26*warm,.94-.4*warm,.87-.86*warm])*(.23+1.74*175/255)
    direct=lit*97/(255*.38)*(.069+1.04*np.maximum(0,dot))
    rgb=direct[:,:,None]*base*[2.22,.70,.233]
    result=rgb*(1-flux[:,:,3:])+flux[:,:,:3]
    assert np.all(result.sum((0,1))<=rgb.sum((0,1))+1e-5)
    rx=(mask & ~lit)
    assert not result[rx & (x!=0)].any()
    return rgb,result,dict(radius=radius,height=height,side=side,material=material,
        shadow_rgb=result[rx].sum(0).tolist(),fraction=(result[rx].sum(0)/rgb.sum((0,1))).tolist())


if __name__=='__main__':
    out=Path(sys.argv[1])
    plate=Image.new('RGB',(1050,806),'#18191d')
    draw=ImageDraw.Draw(plate)
    font=ImageFont.truetype('DejaVuSans.ttf',17)
    for i,title in enumerate(['Off','Dry','Wet','Quartz','Dark']):
        draw.text((160+i*180,15),title,font=font)
    rows=[]
    for j,(radius,h,side,title) in enumerate([(5,3,-1,'Back'),(5,3,1,'Front'),
                                               (5,1,-1,'Flat'),(2.5,1.5,-1,'Small')]):
        draw.text((15,123+184*j),title,font=font)
        for i,m in enumerate(['dry','wet','quartz','dark']):
            src,value,row=cap(radius,h,side,m)
            rows.append(row)
            for col,rgb in [(0,src),(i+1,value)]:
                a=(255*np.sqrt(rgb/(1+rgb))).astype('uint8')
                plate.paste(Image.fromarray(a).resize((170,170),Image.Resampling.NEAREST),
                            (144+180*col,46+184*j))
    plate.save(out/'cap.webp',lossless=True)
    (out/'cap.json').write_text(json.dumps(rows,indent=2))
