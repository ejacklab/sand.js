"""Serial SRR draw check for one generated script, one seed."""
import json
from pathlib import Path
import subprocess
import sys

from views import HERE
from capture import sha
from checks import verified


def check(obs):
    path = Path(obs["path"])
    js = verified(path/"study.js", obs["js"])
    subprocess.run(["node", "--check"], input=js, check=True)
    subprocess.run([sys.executable, "-B", HERE/"views.py", path, str(obs["sweep"]),
                    str(obs["samples"])], check=True)
    names = ["study"] + (["near", "mid", "far"] if obs["sweep"] else [])
    timing = json.loads((path/"draws.json").read_text())
    if set(timing["frames"]) != set(names):
        raise ValueError("Incomplete distance sweep")
    return {key: sha((path/key).read_bytes()) for key in ["draws.json", *(n+".png" for n in names)]}
