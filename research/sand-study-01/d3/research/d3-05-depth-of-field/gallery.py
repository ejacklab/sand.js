"""Export portable measurements and lossless plates from one reviewed wave."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from trials import digest, tag, REFERENCES

INK = "#182027"
LABEL = "#d8e0df"
TITLE = "#ffcf98"


def read(folder, file):
    return json.loads((folder/file).read_text())


def plate(file, heading, subtitle, columns, rows):
    height = rows[0][1][0].height
    width = rows[0][1][0].width
    n = len(columns)
    panel = Image.new("RGB",(172+(width+10)*n,111+(height+9)*len(rows)),INK)
    draw = ImageDraw.Draw(panel)
    font = ImageFont.truetype("DejaVuSans.ttf",15)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf",22)
    bold = ImageFont.truetype("DejaVuSans-Bold.ttf",14)
    draw.text((16,10),heading,fill=TITLE,font=title)
    draw.text((16,44),subtitle,fill=LABEL,font=font)
    for i,col in enumerate(columns):
        draw.text((166+i*(width+10),78),col,font=bold,fill=TITLE)
    expected = []
    for j,(label,images) in enumerate(rows):
        y = 103+j*(height+9)
        draw.multiline_text((15,y+height//2-16),label,fill=LABEL,font=font,spacing=5)
        for i,img in enumerate(images):
            if img.size!=(width,height):
                raise ValueError("Changed crop")
            x = 166+i*(width+10)
            panel.paste(img,(x,y))
            expected.append(((x,y,x+width,y+height),img))
    panel.save(file,lossless=True,method=5)
    with Image.open(file) as saved:
        if any(saved.crop(box).tobytes()!=img.tobytes() for box,img in expected):
            raise ValueError("Lossy export")


def crop(path,x,y,w,h):
    with Image.open(path) as img:
        return img.crop((x,y,x+w,y+h)).convert("RGB")


def export(work, refs, dest):
    dest.mkdir(parents=True,exist_ok=True)
    results = read(work,"results.json")
    references = {}
    for case in REFERENCES:
        key = tag(*case)
        info = read(refs/key,"info.json")
        if info["frame_sha256"]!=digest(refs/key/"frame.png"):
            raise ValueError("Reference changed")
        references[key]=info
    for key,group in results["cases"].items():
        for name,data in group["methods"].items():
            if digest(work/name/(key+".png"))!=data["sha256"]:
                raise ValueError("Changed frame "+name)
    for path in ("results.json","interaction.json","charts/chart.json","picking.json","phase.json","texture.json",
                 "closeup/closeup.json","scale/scale.json"):
        (dest/Path(path).name).write_bytes((work/path).read_bytes())
    (dest/"references.json").write_text(json.dumps(references,indent=2)+"\n")

    rows = []
    for method,label in (("off","Pinhole"),("original","Original · 52"),("prototype","Prototype · 52"),
                         ("disc","A · Disc 32"),("bilateral","B · Bilateral 32"),
                         ("layers","C · Layers 32"),("disc-64","A · Disc 64"),
                         ("combined-64","Combined 64"),("combined_filter-52","Combined + filter"),
                         ("closest-64","C · Closest 64"),("reference","Lens · 128 views")):
        path = refs/"352-32-128/frame.png" if method=="reference" else work/method/"352-32.png"
        rows.append((label,[crop(path,x,y,246,106) for x,y in ((423,361),(1200,55),(885,894))]))
    plate(dest/"study.webp","Study 01    /    What stays sharp?",
          "Row 0.352    ·    wide pupil    ·    2048 × 1152    ·    equal native crops",
          ["Bank and focus","Far grains","Near grains"],rows)

    rows = []
    for method,label in (("original","Original"),("prototype","Prototype"),("disc-64","Disc 64"),
                         ("guard-64","Guard 64"),("selective-64","Selective 64"),
                         ("closest-64","Closest 64"),("combined-64","Combined 64"),("combined_filter-52","Combined + filter"),
                         ("reference","Lens · 128 views")):
        panels = []
        for key in ("180-32","352-32","750-32"):
            path = refs/(key+"-128")/"frame.png" if method=="reference" else work/method/(key+".png")
            panels.append(crop(path,420,335,288,148))
        rows.append((label,panels))
    plate(dest/"rack.webp","Study 01    /    Follow the bank through focus",
          "Same pixels in every panel    ·    focus moves from the far sand toward the camera",
          ["Far · 0.180","Middle · 0.352","Near · 0.750"],rows)

    rows = []
    for method,label in (("original","Original curve"),("prototype","Prototype curve"),
                         ("disc-52","Disc 52"),("disc-64","Disc 64"),
                         ("combined-64","Combined 64"),("combined_filter-52","Combined + filter"),
                         ("reference","Lens · 128 views")):
        panels = []
        for key in ("352-12","352-32"):
            path = refs/(key+"-128")/"frame.png" if method=="reference" else work/method/(key+".png")
            panels.append(crop(path,935,872,346,148))
        rows.append((label,panels))
    plate(dest/"strength.webp","Study 01    /    Near grains at two strengths",
          "Row 0.352    ·    legacy slopes scaled at left    ·    native crops",
          ["Radius 12 or 0.375 × slopes","Radius 32 or native slopes"],rows)

    rows = []
    for name,label in (("pinhole","Pinhole"),("disc","Disc 52"),("reference","Lens · 32 views")):
        path = work/"closeup"/(name+".png")
        rows.append((label,[crop(path,x,y,302,210) for x,y in ((873,471),(940,36),(795,884))]))
    plate(dest/"grain.webp","Grain study    /    Five times the projection scale",
          "Nominal 1.007× magnification    ·    f/32 geometric model    ·    native crops",
          ["Individual grain","Behind focus","In front"],rows)

    rows = []
    for name,label in (("clear","Clear air"),("haze","With airlight"),("landscape","Landscape")):
        panels = [crop(work/"scale"/(name+"-"+k+".png"),1120,26,404,162) for k in ("off","disc")]
        rows.append((label,panels))
    plate(dest/"distance.webp","Study 01    /    Distant contrast",
          "Same far sand    ·    first two rows use radius 32    ·    last row uses radius 0.073",
          ["Pinhole","Disc 52"],rows)

    rows = []
    for name,label in (("original","Original"),("prototype","Prototype"),("disc-64","Disc 64"),
                       ("layers-64","Layers 64"),("linear","Linear 32"),("pyramid","Pyramid 32"),
                       ("closest-64","Closest 64"),("combined-64","Combined 64"),("combined_filter-52","Combined + filter")):
        raw = np.load(work/"charts"/(name+".npy"))
        panels = []
        for block,gain in ((raw[14:62,41:137],1),(raw[95:143,0:96],120)):
            v = np.rint(255*np.clip(block*gain,0,1)**(1/2.2)).astype(np.uint8)
            panels.append(Image.fromarray(v).convert("RGB").resize((288,144),Image.Resampling.NEAREST))
        rows.append((label,panels))
    plate(dest/"points.webp","Optical targets    /    Focused background",
          "Three times native size    ·    point signal ×120 before display gamma",
          ["Near white edge","Defocused white points"],rows)

    rows = []
    stripes = np.load(work/"stripes.npy")
    names = list(read(work,"texture.json")["methods"])
    for method,label in (("off","Pinhole"),("disc-64","Disc 64"),("silhouette-52","Silhouette 52"),
                         ("masked-52","Masked 52"),("bounded-52","Bounded 52"),
                         ("combined_filter-52","Combined + filter"),("mixed-64","Mixed 64")):
        samples = stripes[:,names.index(method)]
        tiles = [Image.fromarray(np.rint(255*np.clip(v,0,1)**(1/2.2)).astype(np.uint8))
                 .convert("RGB").resize((288,144),Image.Resampling.NEAREST) for v in samples]
        rows.append((label,tiles))
    plate(dest/"stripes.webp","Optical targets    /    An edge in front of stripes",
          "Four times native size    ·    far stripes should stay blurred right up to the lip",
          ["Focused lip","Partially defocused lip"],rows)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("dest",type=Path)
    cli.add_argument("--refs",type=Path)
    args = cli.parse_args()
    export(args.work,args.refs or args.work/"pupil",args.dest)
