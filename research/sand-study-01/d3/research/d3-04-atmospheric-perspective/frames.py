"""SRR check for one case. Validate syntax, render and hash evidence."""
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
from PIL import Image
from setup04 import HERE, D3
from capture import sha, metrics
from checks import verified


def check(obs):
    folder = Path(obs["out"])
    for path, digest in obs["inputs"].items():
        verified(folder/path, digest)
    if obs["scene"] == "study":
        subprocess.run(["node", "--check"], input=(folder/obs["script"]).read_bytes(), check=True)
    start = time.perf_counter()
    result = json.loads(subprocess.check_output([
        sys.executable, "-B", HERE/"render.py", obs["scene"], folder, obs["model"],
        obs["control"], obs["png"]]))
    result["seconds"] = round(time.perf_counter()-start, 3)
    image = folder/obs["png"]
    rgb = np.array(Image.open(image).convert("RGB"))
    result["rgb_sha"] = sha(rgb.tobytes())
    if obs["scene"] == "study":
        result.update(metrics(image.read_bytes()))
        if obs["model"] == "clear" and obs["control"] == "normal":
            original = D3.parent/"Sand-Study-01.png"
            verified(original, "87082f648c85a6d7f7cbb000a40d4e177685457ec3d4e0ee841c6cd0bcb74277")
            if not np.array_equal(rgb, np.array(Image.open(original).convert("RGB"))):
                raise ValueError("Original Study 01 differs")
    elif rgb.shape != (864,1536,3) or rgb.std() < 1:
        raise ValueError("Invalid dune image")
    result["files"] = {f: sha((folder/f).read_bytes()) for f in [obs["png"], *obs["extra"]]}
    return result
