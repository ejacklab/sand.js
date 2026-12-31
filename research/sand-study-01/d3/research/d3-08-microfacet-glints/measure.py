"""Measure full frames and losslessly archive native crops and diagnostic signals."""
from pathlib import Path
import sys
from io import BytesIO
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import label
from models import CONTROLS, MAIN, source
from checks import save, verified
from capture import sha

Y = [.2126,.7152,.0722]


def read(folder,row,suffix):
    path = next(p for p in row["files"] if p.endswith("-"+suffix+".png"))
    data = verified(folder/path,row["files"][path])
    return np.array(Image.open(BytesIO(data)).convert("RGB"))


def webp(path,im):
    b = BytesIO()
    im.save(b,"WEBP",lossless=True,method=4)
    assert Image.open(BytesIO(b.getvalue())).tobytes()==im.tobytes()
    save(path,b.getvalue())


def plate(path,rows,headings):
    offsets = np.cumsum([150]+[p.width+8 for p in rows[0][1]])
    step = rows[0][1][0].height+8
    out = Image.new("RGB",(offsets[-1],42+step*len(rows)),"#151b20")
    labeler = ImageDraw.Draw(out)
    font = ImageFont.load_default(size=16)
    for x,title in zip(offsets,headings):
        labeler.text((x,10),title,font=font,fill="#f9c493")
    for i,(title,imgs) in enumerate(rows):
        y = 42+step*i
        labeler.text((10,y+step//2-15),title,font=font,fill="white")
        for x,img in zip(offsets,imgs):
            out.paste(img,(x,y))
    webp(path,out)


def stats(im,raw,base):
    y = im@Y
    d = (im.astype(float)-base)@Y
    high = d>=16
    ids,n = label(high,np.ones((3,3)))
    size = np.bincount(ids.ravel())[1:]
    bank = y[390:460,270:650]
    hollow = y[350:400,515:770]
    return dict(raw_ceiling=int((raw.max(2)==255).sum()),clipped=int((im.max(2)==255).sum()),
                mean_delta=float(d.mean()),mae=float(np.abs(d).mean()),peak=float(d.max()),
                points=int(high.sum()),spread=int((d>=2).sum()),components=n,
                singles=int((size==1).sum()),largest=int(size.max(initial=0)),
                p95_size=float(np.quantile(size,.95)) if n else 0,
                bank=float((np.abs(np.diff(bank,axis=0)).mean()+np.abs(np.diff(bank,axis=1)).mean())*.5),
                hollow=float(hollow.mean()),hollow_std=float(hollow.std()),
                shell=float(y[533:643,1244:1422].mean()))


def crop(im,x,y,w=300,h=136):
    return Image.fromarray(im[y:y+h,x:x+w])


def measure(folder,dest,names=MAIN,extra=()):
    frames = {}
    for wave in ("controls","models",*extra):
        record = json.loads((folder/(wave+".json")).read_text())
        save(dest/(wave+".json"),(folder/(wave+".json")).read_bytes())
        for k,v in record["frames"].items():
            if frames.setdefault(k,v)!=v:
                raise ValueError("Mixed controls")
    orig,off = [read(folder,frames[n],"focus") for n in ("original","off")]
    ablations,models,report,spots = [],[],{},[]
    for n,row in frames.items():
        im,raw = [read(folder,row,s) for s in ("focus","raw")]
        if sha(im.tobytes())!=row["rgb"] or sha(source(n).encode())!=row["script_sha"]:
            raise ValueError("Stale case "+n)
        r = stats(im,raw,off)
        if n in CONTROLS:
            r["removed"] = stats(orig,raw,im)["points"]
            delta = (orig.astype(float)-im)@Y
            r.update(removed_mean=float(delta.mean()),removed_peak=float(delta.max()))
            change = np.clip(6*(orig.astype(float)-im),0,255).astype("uint8")
            ablations.append((n,[crop(im,1080,300),crop(change,1080,300),
                                  crop(im,1240,520),crop(change,1240,520)]))
        if n in names:
            direct = np.clip((im.astype(float)-off)*6,0,255).astype("uint8")
            patch = crop(im,230,321,128,80)
            spots.append((n,[patch.resize((512,320),Image.Resampling.NEAREST),
                             crop(direct,230,321,128,80).resize((512,320),Image.Resampling.NEAREST)]))
            r["pixel_294_361"] = im[361,294].tolist()
            loss = (orig.astype(float)-im)@Y
            r["loss_vs_original"] = dict(max=float(loss.max()),mean=float(loss.mean()),
                                         eight=int((loss>=8).sum()),sixteen=int((loss>=16).sum()))
            models.append((n,[crop(im,1330,300),crop(direct,1330,300),
                              crop(im,335,288),crop(im,1240,520)]))
        report[n]=r
        print(n,r["raw_ceiling"],r["points"],r["singles"],round(r["bank"],4),round(r["mean_delta"],4))
    plate(dest/"spot.webp",[row for row in spots if row[0] in ("original","off","limited")],
          ["Point (294, 361) at center, 4x","Direct difference x6, 4x"])
    plate(dest/"attribution.webp",ablations,["Lit grains","Removed x6","Shell","Removed x6"])
    plate(dest/"models.webp",models,["Lit field","Direct x6","Bank and shadow","Shell"])
    save(dest/"frames.json",(json.dumps(report,indent=2)+"\n").encode())


if __name__=="__main__":
    measure(Path(sys.argv[1]),Path(sys.argv[2]),MAIN+("limited",),("refine",))
