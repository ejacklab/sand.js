"""Native matched patches for four single-effect interaction checks."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

from measure import read

CASES = [("pbr", "Beckmann", 1450, 310), ("scatter", "Scattering", 515, 245),
         ("shadow", "Occlusion", 515, 300), ("focus", "Focus", 8, 7)]


def plate(out, dest):
    sheet = Image.new("RGB", (1200, 612), "#17191c")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans.ttf", 18)
    for i, label in enumerate(["Original", "Original + effect", "Mixed", "Mixed + effect"]):
        draw.text((140+265*i, 14), label, font=font, fill="#f8d29c")
    values = []
    for j, (effect, label, x, y) in enumerate(CASES):
        draw.text((12, 105+140*j), label, font=font)
        for i, key in enumerate(["original", "original-"+effect, "mixed", "mixed-"+effect]):
            folder = key+"_83704216"
            read(out, folder)
            with Image.open(out/folder/"study.png") as frame:
                if effect == "focus":
                    values.append(frame.getpixel((135,70))[0])
                sheet.paste(frame.crop((x,y,x+259,y+134)), (140+265*i, 50+140*j))
    print("Focus red levels at (135,70)", values)
    sheet.save(dest, lossless=True)
    if Image.open(dest).convert("RGB").tobytes() != sheet.tobytes():
        raise ValueError("Plate changed")


if __name__ == "__main__":
    plate(*map(Path, sys.argv[1:]))
