"""Assemble labeled, lossless native-size crops from verified capture jobs."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

from measure import read
from run import FIRST, SEEDS

TITLES = dict(original="Original", probe="Fixed cuts", shape="Varied cuts",
              sort="Size sorting", space="Spacing", mixed="Mixed caps",
              indexed="Indexed sort", partial="Partial sorting", combined="Mixed + spacing")
SCALES = [("near", "Close     /     1,100", 770, 462),
          ("mid", "Intermediate     /     5,400", 770, 462),
          ("far", "Distant     /     10,800", 770, 462)]


def make(out, dest, names, columns, width=508, height=228, seed=SEEDS[0]):
    left, gap, header = 168, 6, 55
    sheet = Image.new("RGB", (left+(width+gap)*len(columns), header+(height+gap)*len(names)), "#17191c")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans.ttf", 18)
    strong = ImageFont.truetype("DejaVuSans-Bold.ttf", 19)
    for i, (_, label, _, _) in enumerate(columns):
        draw.text((left+(width+gap)*i, 15), label, font=strong, fill="#f8d29c")
    crops = []
    for j, name in enumerate(names):
        key = f"{name}_{seed}"
        read(out, key)
        y = header+(height+gap)*j
        draw.text((12, y+height//2), TITLES[name], font=font, fill="#faf6f1", anchor="lm")
        for i, (view, _, x0, y0) in enumerate(columns):
            pos = (left+(width+gap)*i, y)
            with Image.open(out/key/f"{view}.png") as im:
                tile = im.crop((x0,y0,x0+width,y0+height)).convert("RGB")
            crops.append((pos,tile))
            sheet.paste(tile, pos)
    sheet.save(dest, lossless=True, method=4)
    check = Image.open(dest).convert("RGB")
    for (x,y), crop in crops:
        if check.crop((x,y,x+width,y+height)).tobytes() != crop.tobytes():
            raise ValueError("Crop changed")


if __name__ == "__main__":
    out, dest = map(Path, sys.argv[1:3])
    dest.mkdir(exist_ok=True)
    make(out, dest/"first.webp", FIRST, SCALES)
    if len(sys.argv)>3:
        extra = ("indexed",)+tuple(sys.argv[3:])
        make(out, dest/"later.webp", ("original","space",*extra), SCALES)
        make(out, dest/"controls.webp", (*FIRST,*extra),
             [("study","Lip and hollow",440,245), ("study","Distant shell",1680,127),
              ("study","Soft foreground",457,855)], 340, 156)
