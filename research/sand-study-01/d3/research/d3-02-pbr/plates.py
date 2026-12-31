"""Direct RGB crops from the archived frames and a nearest-neighbor spot inspection."""
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

from archive import recover, store
from measure import increments

SECTIONS = {
    "controls": ["baseline", "off", "probe50", "probe100"],
    "models": ["baseline", "ggx", "beckmann", "pair"],
    "widths": ["baseline", "ggx10", "beck11", "beckmann", "beck15"],
}
LABELS = {
    "baseline": ("Original", "Study 01"), "off": ("Glint off", "Diagnostic"),
    "probe50": ("Probe", "50% blend"), "probe100": ("Probe", "Full strength"),
    "ggx": ("GGX", "0.13019"), "beckmann": ("Beckmann", "0.13019"),
    "pair": ("Dual GGX", "0.08 + 0.24"), "ggx10": ("GGX", "0.10"),
    "beck11": ("Beckmann", "0.11"), "beck15": ("Beckmann", "0.15")
}
CROPS = [
    ("Lip", (210, 291, 500, 451)),
    ("Lit grains", (1390, 289, 1680, 449)),
    ("Shell", (1190, 510, 1480, 670)),
    ("Spot at 5x", (1537, 368, 1578, 400)),
]


def plate(images, names):
    sheet = Image.new("RGB", (1270, 66+170*len(names)), "#191b1d")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=21)
    font = ImageFont.load_default(size=17)
    for i, (label, region) in enumerate(CROPS):
        x = 146+i*300
        draw.text((x, 17), label, font=title, fill="#ffdc9c")
        for j, name in enumerate(names):
            y = 54+j*170
            crop = Image.fromarray(images[name]).crop(region)
            if i == 0:
                model, setting = LABELS[name]
                draw.text((14, y+55), model, font=title, fill="white")
                draw.text((14, y+84), setting, font=font, fill="#d3c9bb")
            if i == 3:
                crop = crop.resize((205, 160), Image.Resampling.NEAREST)
            sheet.paste(crop, (x, y))
    png = BytesIO()
    sheet.save(png, format="PNG")
    return png.getvalue()


def main(folder):
    images = dict(recover(folder))
    for section, names in SECTIONS.items():
        store(folder/(section+".png"), plate(images, names))
    thresholds = [1, 2, 3, 4, 8, 12, 16, 20, 24, 32, 48, 64]
    counts = {}
    for name, image in images.items():
        diff = increments(image[230:460, 200:1700], images["off"][230:460, 200:1700])
        counts[name] = [int((diff >= t*10000).sum()) for t in thresholds]
    store(folder/"thresholds.json",
          (json.dumps(dict(thresholds=thresholds, counts=counts), indent=2)+"\n").encode())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
