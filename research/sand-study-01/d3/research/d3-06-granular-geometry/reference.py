"""Measure display-luma gradient anisotropy without resizing any frame."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image

PHOTOS = {
    "IMG_0202.JPG": "c3f0188c6abf7306cb3c830c40c65715be25e8c76b31434913a7f8f974d05e01",
    "IMG_0229.JPG": "e037ad4ef4e97867b487a90a77bd6eef06d4f27ac81c2ac8e24c511bbd4c4848",
    "IMG_0249.JPG": "9070e309ad96f04b4d40ea6a29b6d8761ac2d7cc7b4cac5f8b51e1acfd7bf948",
    "IMG_0254.JPG": "16f6e5d60f6a23e378fdac846e663dd3fd55f1c8de9c7b7ac3d372516cada9f4",
}


def gradients(tile, step):
    dx = tile[step:-step, 2*step:] - tile[step:-step, :-2*step]
    dy = tile[2*step:, step:-step] - tile[:-2*step, step:-step]
    xx, yy, xy = (dx*dx).mean(), (dy*dy).mean(), (dx*dy).mean()
    if xx + yy == 0:
        raise ValueError("No gradient energy")
    return np.hypot(xx - yy, 2*xy) / (xx + yy), yy / (xx + yy)


def check():
    y, x = np.indices((180, 180), dtype=float)
    for step in (1, 3):
        np.testing.assert_allclose(gradients(2*x + y, step), (1, 0.2))
        np.testing.assert_allclose(gradients((x-89.5)**2 + (y-89.5)**2, step), (0, 0.5), atol=1e-12)
        tile = x*y + x
        np.testing.assert_allclose(gradients(tile, step)[0],
                                   gradients(np.rot90(tile)*0.5 + 42, step)[0])


def measure(path, expected_size):
    digest = sha256(path.read_bytes()).hexdigest()
    if path.name in PHOTOS and digest != PHOTOS[path.name]:
        raise ValueError(f"Unexpected photo hash for {path}")
    with Image.open(path) as image:
        if image.size != expected_size:
            raise ValueError(f"Unexpected dimensions for {path}")
        cx, cy = image.width//2, image.height//2
        box = (cx-360, cy-180, cx+360, cy+180)
        luma = np.asarray(image.crop(box).convert("RGB")) @ [0.2126, 0.7152, 0.0722]
    result = dict(sha256=digest, crop=box)
    for step in (1, 3):
        values, vertical = zip(*(gradients(luma[y:y+180, x:x+180], step)
                  for y in (0, 180) for x in range(0, 720, 180)))
        result[f"step_{step}"] = dict(tiles=np.round(values, 6).tolist(),
                                      median=round(float(np.median(values)), 6),
                                      median_y_share=round(float(np.median(vertical)), 6))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos", type=Path)
    parser.add_argument("near", type=Path)
    args = parser.parse_args()
    check()
    results = {name: measure(args.photos/name, (2592, 1944)) for name in PHOTOS}
    results["original_83704216/near.png"] = measure(args.near, (2048, 1152))
    print(json.dumps(results, indent=2, allow_nan=False))
