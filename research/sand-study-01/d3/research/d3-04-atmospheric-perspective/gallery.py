"""Archive native crops and full-resolution, lossless landscape comparisons."""
from io import BytesIO
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from setup04 import HERE
from checks import verified, save
from variants import CASES, LANDSCAPES

LABEL = {"clear":"Clear", "probe50":"Probe 50%", "probe100":"Probe 100%",
         "uniform":"A  Uniform", "layer":"B  Height", "directional":"C  Two steps",
         "angled":"B1  Directional", "four":"C4  Four steps"}


def encode(image):
    b = BytesIO()
    image.save(b,format="WEBP",lossless=True,method=4)
    raw = b.getvalue()
    if image.tobytes()!=Image.open(BytesIO(raw)).convert("RGB").tobytes():
        raise ValueError("Lossy conversion")
    return raw


def sheet(rows, crops):
    margin = 178
    height = crops[0][1][3]-crops[0][1][1]
    width = sum(b[2]-b[0]+9 for _,b in crops)
    out = Image.new("RGB", (width+margin,52+(height+9)*len(rows)), "#151b21")
    draw = ImageDraw.Draw(out)
    font = ImageFont.load_default(size=19)
    label = ImageFont.load_default(size=16)
    x = margin
    for title, box in crops:
        draw.text((x,14),title,fill="#ffce98",font=font)
        for i,(name,path) in enumerate(rows):
            y = 52+i*(height+9)
            if x==margin:
                draw.text((16,y+height//2-13),name,fill="white",font=label)
            with Image.open(path) as image:
                out.paste(image.crop(box),(x,y))
        x += box[2]-box[0]+9
    return encode(out)


def gallery(folder, dest):
    dest.mkdir(parents=True,exist_ok=True)
    rows = {}
    for wave in ["models","interactions","refine","weather","simplify"]:
        for key, row in json.loads((folder/(wave+".json")).read_text())["results"].items():
            if key in rows and rows[key]["rgb_sha"]!=row["rgb_sha"]:
                raise ValueError("Inconsistent frames")
            rows[key] = row
            verified(folder/(key+".png"),row["files"][key+".png"])
    for n in LANDSCAPES:
        with Image.open(folder/("dunes-normal-"+n+".png")) as im:
            save(dest/(n+".webp"),encode(im.convert("RGB")))
    depth = folder/"distance.npy"
    verified(depth,rows["dunes-normal-clear"]["files"][depth.name])
    zones = np.digitize(np.load(depth),[200,1500,2500,15000])+1
    mask = BytesIO()
    Image.fromarray((zones%5).astype(np.uint8)).save(mask,format="PNG")
    save(dest/"ranges.png",mask.getvalue())
    near = [("Hollow and sunlit bank",(303,235,845,455)),
            ("Sharp grains",(1240,208,1560,428)),("Far shell",(1650,90,1930,310))]
    distant = [("Toward sun",(18,121,475,343)),("Across ridges",(1050,121,1507,343)),
               ("Near ripples",(1040,602,1320,824))]
    def cases(scene, names):
        return [(LABEL[n],folder/(scene+"-normal-"+n+".png")) for n in names]
    save(dest/"close.webp",sheet(cases("study",CASES),near))
    save(dest/"landscape.webp",sheet(cases("dunes",("clear","probe100","uniform","layer",
                                                     "angled","directional","four")),distant))
    pairs = [(title+suffix,folder/f"study-{c}-{n}.png") for c,title in
             [("normal","Stock"),("dust","Dust"),("lens","Lens")]
             for n,suffix in [("clear",""),("probe50"," + probe")]]
    save(dest/"interaction.webp",sheet(pairs,near))
    weather = [(label,folder/("dunes-normal-"+key+".png")) for label,key in (
        ("A    15 km","uniform"), ("A    50 km","uniform50"),
        ("B1   50 km","angled50"), ("C2   50 km","directional50"),
        ("B1   15 km","angled"), ("C2   15 km","directional"),
        ("B1    5 km","angled5"), ("C2    5 km","directional5"))]
    save(dest/"weather.webp",sheet(weather,distant))


if __name__ == "__main__":
    gallery(Path(sys.argv[1]),Path(sys.argv[2]))
