"""SRR checker for a single terrain draw. The harness source is an explicit input."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check(obs):
    out = Path(obs["directory"])
    kind = obs["kind"]
    subprocess.run([sys.executable, "-B", "terrain.py", out, str(obs["pitch"]),
                    "0.5" if kind == "half" else "1", str(int(kind != "eye")),
                    *(["--crop"] if kind == "window" else [])], check=True)
    timing = json.loads((out / "timing.json").read_text())
    if timing["triangles"] != 11796480 or len(timing["ms"]) != 5:
        raise ValueError("Unexpected terrain or sample count")
    files = ["timing.json", "world.npy", "color.npy"]
    if kind == "eye":
        files.append("top.bin")
    return {name: digest(out / name) for name in files}
