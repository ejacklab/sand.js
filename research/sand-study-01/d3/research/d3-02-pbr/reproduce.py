"""Replay the completed D3-02 decisions. Each wave gets its own SRR review."""
import argparse
import json
from pathlib import Path

from run import run, HERE


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path("../../.runs/pbr02"))
    args = cli.parse_args()
    for wave in json.loads((HERE/"evidence/waves.json").read_text()):
        run(args.out, wave["case"], wave["models"], wave["question"])
