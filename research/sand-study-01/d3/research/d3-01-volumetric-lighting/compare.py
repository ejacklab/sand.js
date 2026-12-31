"""Build native-pixel comparisons and verify a complete local capture set."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

LABELS = {
    "baseline": "Clear air",
    "D3-01": "Original probe",
    "A": "A   Integrated density",
    "B": "B   Horizon",
    "C": "C   Solar extinction",
    "B16": "B   16 steps",
    "BC16": "B + C   16 steps",
    "probe-light": "Original probe   /   0.25",
    "BC16-light": "B + C   16 steps   /   0.25",
}


def compare(path):
    frames = json.loads(path.read_text())["frames"]
    if frames.keys() != LABELS.keys():
        raise ValueError("Expected all controls, experiments and follow-ups")
    width, height = 432, 248
    sheet = Image.new("RGB", (3*width, 3*(height+44)), "#191d22")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=19)
    images = {}
    for i, (name, title) in enumerate(LABELS.items()):
        record = frames[name]
        png = path.parent / record["png"]
        if hashlib.sha256(png.read_bytes()).hexdigest() != record["png_sha"]:
            raise ValueError(f"Invalid {name} capture")
        image = Image.open(png).convert("RGB")
        if image.size != (2048, 1152):
            raise ValueError(image.size)
        images[name] = np.asarray(image, dtype=np.int16)
        x, y = (i % 3)*width, (i // 3)*(height+44)
        draw.text((x+12, y+10), title, fill="#f8e4ca", font=font)
        sheet.paste(image.crop((422, 218, 422+width, 218+height)), (x, y+44))
    sheet.save(path.parent/"crops.png")
    for key, base in [("B16", "B"), ("BC16", "B16"), ("BC16-light", "probe-light")]:
        delta = np.abs(images[key]-images[base])
        print(key, base, "mean absolute difference", round(float(delta.mean()), 6))


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
