"""Plot unit-sun in-scatter for the controlled ridge profile."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont
from transport import integrate


def plot(path):
    sheet = Image.new("RGB", (1000, 480), "#161e26")
    draw = ImageDraw.Draw(sheet)
    label = ImageFont.load_default(size=17)
    draw.text((40, 20), "Light scattered toward the eye   /   full dust", font=ImageFont.load_default(size=25))
    for i in range(6):
        y = 400-60*i
        draw.line((100, y, 940, y), fill="#38444e")
        draw.text((84, y), f"{i*.004:.3f}", font=label, anchor="rm")
    for i in range(0, 241, 40):
        draw.text((100+3.5*i, 414), str(i), font=label, anchor="mt")
    draw.text((520, 445), "Receiver cell toward the ridge at 250", font=label, anchor="mt")
    for i, (mode, title, steps, color) in enumerate([
        ("probe", "Original probe", 8, "#ffa06a"),
        ("C", "C", 8, "#d689dd"),
        ("B", "B", 8, "#8db8ff"),
        ("BC", "BC16", 16, "#57ddbc"),
        ("dense", "Reference", 1024, "#ffffff"),
    ]):
        x = 100+170*i
        draw.line((x, 73, x+24, 73), fill=color, width=4)
        draw.text((x+32, 73), title, font=label, anchor="lm", fill=color)
        _, scatter, _ = integrate(mode, 1., steps)
        points = [(100+3.5*j, 400-15000*s) for j, s in enumerate(scatter)]
        draw.line(points, fill=color, width=2 if i == 4 else 4)
    sheet.save(path)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
