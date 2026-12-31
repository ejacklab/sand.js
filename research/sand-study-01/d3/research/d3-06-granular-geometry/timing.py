"""Benchmark Study 01 generation. Optional positional names append refinements."""
import argparse
import difflib
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from capture import sha
from experiment import study
from modules.common import replace_once
import variants


FIRST = ["original", "probe", "shape", "sort", "space", "indexed"]
DOM = "const canvas = document.querySelector('#sand'), message = document.querySelector('#msg');"
START = "tint[i*4+1]=random()*225;\n  }"
STOP = "// A pair of horizons from the low sun."
DRIVER = """
const hash=require('node:crypto').createHash;
const digest=a=>hash('sha256').update(a).digest('hex');
let stampStart, stampEnd;
const start=performance.now();
const {top,tint}=makeSurface();
const end=performance.now();
const peak=process.resourceUsage().maxRSS;
console.log(JSON.stringify({
  total_ms:end-start, stamp_ms:stampEnd-stampStart, peak_rss_kib:peak,
  top_sha:digest(top), tint_sha:digest(tint), final_seed:seed
}));
"""


def benchmark(script, scale):
    prefix, _ = script.split("function render(){")
    source = replace_once(prefix, DOM, "")
    source = replace_once(source, START, START + "\n  stampStart=performance.now();")
    source = replace_once(source, STOP, "stampEnd=performance.now();\n  " + STOP)
    source = replace_once(source, "W*H*.175", f"W*H*.175*{scale}")
    result = subprocess.check_output(["node", "-"], input=source + DRIVER, text=True)
    row = json.loads(result)
    if not (0 < row["stamp_ms"] < row["total_ms"] and row["peak_rss_kib"] > 0):
        raise ValueError("Missing or invalid generation measurements")
    return row


def budget(original, script):
    changes = list(difflib.ndiff(original.splitlines(), script.splitlines()))
    # Named backing stores in the pinned source, including top.slice().
    w, h = 2304, 2560
    buffers = dict(table=65536*4, top=w*h*4, tint=w*h*4, bed=w*h*4,
                   base=(w//3+1)*((h+2)//3+1)*4, horizons=2*w*4)
    if "const crowd=new Float32Array(W*H);" in script:
        buffers["crowd"] = w*h*4
    return dict(added=sum(line.startswith("+ ") for line in changes),
                removed=sum(line.startswith("- ") for line in changes),
                typed_bytes=sum(buffers.values()), buffers=buffers,
                script_sha=sha(script.encode()))


def run(names):
    if len(set(names)) != len(names):
        raise ValueError("Duplicate variant")
    original, _ = study()
    scripts = {name: variants.apply(original, name) for name in names}
    rows, hashes, seeds = [], {}, {}
    for i, scale in enumerate([1]*5 + [.5, 1.5]):
        offset = i % len(names)
        for name in names[offset:] + names[:offset]:
            row = benchmark(scripts[name], scale)
            pair = row["top_sha"], row["tint_sha"]
            if hashes.setdefault((name, scale), pair) != pair:
                raise ValueError(f"Inconsistent generated arrays for {name} at {scale}")
            if seeds.setdefault(scale, row["final_seed"]) != row["final_seed"]:
                raise ValueError(f"Divergent final RNG for {name} at {scale}")
            rows.append(dict(name=name, scale=scale, round=i+1 if scale == 1 else 1, **row))
    summary = {}
    for name, script in scripts.items():
        full = [row for row in rows if row["name"] == name and row["scale"] == 1]
        summary[name] = budget(original, script)
        for field in ("stamp_ms", "total_ms", "peak_rss_kib"):
            values = [row[field] for row in full]
            summary[name][field] = dict(median=statistics.median(values), p95=max(values))
    return dict(node=subprocess.check_output(["node", "-v"], text=True).strip(),
                platform=platform.platform(), endian=sys.byteorder, seed=83704216,
                summary_1x=summary, runs=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extra", nargs="*")
    print(json.dumps(run(FIRST + parser.parse_args().extra), indent=2))
