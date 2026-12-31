"""Pack exact RGB differences or recover all ten PNGs without a browser or SRR."""
import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path
import zlib

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parents[2] / "Sand-Study-01.png"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def store(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Would overwrite different evidence: {path}")
    else:
        with path.open("xb") as stream:
            stream.write(data)


def reference(report):
    if digest(REFERENCE.read_bytes()) != report["environment"]["reference"]:
        raise ValueError("Unexpected Study 01 reference")
    return np.array(Image.open(REFERENCE).convert("RGB"))


def pack(packet, folder):
    report = json.loads(packet.read_text())
    original = reference(report)
    folder.mkdir(parents=True, exist_ok=True)
    report.pop("review")
    for name, row in report["results"].items():
        png = (packet.parent / row["png"]).read_bytes()
        rgb = np.array(Image.open(BytesIO(png)).convert("RGB"))
        if digest(png) != row["png_sha"] or digest(rgb.tobytes()) != row["rgb_sha"]:
            raise ValueError(f"Capture mismatch for {name}")
        if name != "baseline":
            # uint8 differences wrap modulo 256. Addition reverses them exactly.
            delta = zlib.compress((rgb-original).tobytes(), 9)
            row["delta"] = name+".rgb.z"
            row["delta_sha"] = digest(delta)
            store(folder/row["delta"], delta)
        elif not np.array_equal(rgb, original):
            raise ValueError("The archive requires a pixel-identical baseline")
        row.pop("record")
    store(folder/"frames.json", (json.dumps(report, indent=2)+"\n").encode())


def recover(folder):
    report = json.loads((folder/"frames.json").read_text())
    original = reference(report)
    for name, row in report["results"].items():
        rgb = original
        if name != "baseline":
            delta = (folder/row["delta"]).read_bytes()
            if digest(delta) != row["delta_sha"]:
                raise ValueError(f"Bad delta for {name}")
            rgb = original + np.frombuffer(zlib.decompress(delta), np.uint8).reshape(original.shape)
        if digest(rgb.tobytes()) != row["rgb_sha"]:
            raise ValueError(f"Decoded RGB mismatch for {name}")
        yield name, rgb


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, help="Directory containing frames.json and the deltas")
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--pack", type=Path, metavar="LOCAL_REVIEW_JSON")
    action.add_argument("--extract", type=Path, metavar="OUTPUT_FOLDER")
    options = cli.parse_args()
    if options.pack:
        pack(options.pack, options.folder)
    else:
        options.extract.mkdir(exist_ok=True, parents=True)
        for name, rgb in recover(options.folder):
            buf = BytesIO()
            Image.fromarray(rgb).save(buf, format="PNG")
            store(options.extract/(name+".png"), buf.getvalue())
            print(name, digest(rgb.tobytes()))
        store(options.extract/"compare.html", (HERE/"compare.html").read_bytes())
