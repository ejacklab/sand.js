"""Create lossless equal-zoom comparison plates from verified SRR renders."""
import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from passes import digest

ORIGINS = {.25:(405,386), .4:(322,318), .65:(293,206)}
LABELS = [
    ("dry","Original dry terrain"), ("wet","Shallow bed · reflection off"),
    ("legacy-off","Original pool · reflection off"), ("legacy","Original pool · reflection on"),
    ("sky","A   Distant sky"), ("mirror","B   Half-size mirror"),
    ("rough","C   Broad filter · σ 3"), ("narrow","C1   Narrow filter · σ 1"),
    ("guarded","C2   Water-only taps · σ 1"), ("cropped","B1   Full detail in pool rectangle")
]


def plate(folder, pitch, out):
    x,y = ORIGINS[pitch]
    w,h = 496,230
    report = json.loads((folder/"results.json").read_text())
    page = Image.new("RGB",(1040,74+5*(h+48)+16),"#141b20")
    draw = ImageDraw.Draw(page)
    label = ImageFont.truetype("DejaVuSans.ttf",16)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf",23)
    draw.text((18,12),f"Study 01    /    Reflections at {math.degrees(math.asin(pitch)):.1f}° elevation",
              font=title,fill="#f5d4a8")
    draw.text((18,46),f"2048 × 1152     ·     native pixels     ·     crop from ({x}, {y})     ·     fixed light, seed and focus setting",
              font=label,fill="#afc0c7")
    originals = []
    for i,(name,caption) in enumerate(LABELS):
        path = folder/name/"frame.png"
        if digest(path)!=report["results"][name]["frame_sha256"]:
            raise ValueError(f"Changed render {name}")
        left,top = 16+(i%2)*(w+16),74+(i//2)*(h+48)
        draw.text((left,top+9),caption,font=label,fill="#f8f7f1")
        with Image.open(path) as frame:
            crop = frame.crop((x,y,x+w,y+h))
        page.paste(crop,(left,top+35))
        originals.append(((left,top+35,left+w,top+35+h),crop))
    page.save(out,lossless=True,method=5)
    with Image.open(out) as encoded:
        for rect,expected in originals:
            if encoded.crop(rect).tobytes()!=expected.tobytes():
                raise ValueError("Lossy crop")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("state",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("pitch",nargs="+",type=float,choices=ORIGINS)
    args = cli.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    centers = {}
    for pitch in args.pitch:
        folder = args.state/str(pitch)
        plate(folder,pitch,args.output/f"pitch-{pitch}.webp")
        (args.output/f"pitch-{pitch}.json").write_bytes((folder/"results.json").read_bytes())
        record, = folder.glob("snap-*.json")
        result = json.loads(record.read_text())["result"]
        if digest(folder/"snap/frame.png")!=result["frame_sha256"]:
            raise ValueError("Changed center-only ablation")
        centers[str(pitch)] = result
    if set(args.pitch)==set(ORIGINS):
        (args.output/"centers.json").write_text(json.dumps(centers,indent=2,sort_keys=True)+"\n")
