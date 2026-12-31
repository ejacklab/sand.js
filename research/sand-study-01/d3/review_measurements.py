"""Reproduce the pilot reviewer's post-hoc diagnostics on the three saved PNGs."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from capture import sha


def measure(path):
    obs = json.loads(path.read_text())["result"]
    image = path.parent / obs["png"]
    if sha(image.read_bytes()) != obs["png_sha"]:
        raise ValueError("Frame checksum mismatch")
    y = np.array(Image.open(image).convert("RGB"),dtype=float) @ [.2126,.7152,.0722]

    def detail(a):
        horizontal = np.abs(np.diff(a,axis=1))
        vertical = np.abs(np.diff(a,axis=0))
        return round(float((horizontal.mean()+vertical.mean())/2), 4)

    def edge(values):
        bins = values.reshape(-1,10).mean(axis=1)
        return {"profile": np.round(bins,3).tolist(),
                "max_step": round(float(np.abs(np.diff(bins)).max()),3)}

    return {"sha256": obs["png_sha"],
            "interior_detail": detail(y[345:405,500:700]),
            "sunlit_detail": detail(y[250:400,1300:1600]),
            "lip_p95": round(float(np.percentile(y[391:416,335:440],95)),3),
            "upper":edge(y[128:192,440:560].mean(axis=0)),
            "lower":edge(y[690:760,825:865].mean(axis=1))}


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path(".runs/pilot")
    results = {}
    for key in ("baseline", "D3-11", "D3-12"):
        records = list(folder.glob(key + "-*.json"))
        if len(records) != 1:
            sys.exit(f"Expected one {key} record in {folder}. Run both pilot plans in a fresh folder.")
        results[key] = measure(records[0])
    print(json.dumps(results, indent=2))
