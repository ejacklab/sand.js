"""Run from d3. Keep private SRR state and generated HTML in .runs."""
import difflib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from srr import run_group, prepare_review

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import capture
import checks
import experiment
import workflow
import variants
from modules import d3_01_volumetric


def pixels(data):
    path = OUT / data["png"]
    checks.verified(path, data["png_sha"])
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)


def measure(data, clear, prototype):
    rgb = pixels(data)
    y = rgb @ np.array([.2126, .7152, .0722])
    rim = y[245:285, 515:770]
    return dict(data, contrast=round(float(rim.mean()-y[350:400, 515:770].mean()), 4),
                grain=round(float(np.sqrt(np.mean(np.diff(rim, axis=1)**2))), 4),
                mae_clear=round(float(np.abs(rgb-clear).mean()), 6),
                mae_probe=round(float(np.abs(rgb-prototype).mean()), 6))


def terrain_shader(script):
    return script.split("fragmentShader:", 1)[1].split("`")[1].splitlines()


def compare(names):
    source, page = experiment.study()
    plan = json.loads((HERE/"plan.json").read_text())
    control = experiment.run_selections(plan["run"], OUT, True)
    clear, probe = (control[k].result for k in ("baseline", "D3-01"))
    runtime = capture.environment()
    jobs = {}
    scripts = {"baseline": source, "D3-01": d3_01_volumetric.apply(source, 1.)}
    for name in names:
        amount = .25 if name.endswith("-light") else 1.
        mode = name.removesuffix("-light")
        steps = 16 if mode in ("B16", "BC16") else 8
        if mode == "probe":
            script = d3_01_volumetric.apply(source, amount)
        elif mode == "BC16":
            script = variants.horizon(variants.apply(source, amount, "C"), steps)
        else:
            script = variants.apply(source, amount, "B" if mode == "B16" else mode, steps)
        scripts[name] = script
        obs = dict(out=str(OUT), id=name, runtime=runtime, steps=steps, amount=amount,
                   reference=dict(file=clear["png"], sha=clear["png_sha"]),
                   variants=capture.sha((HERE/"variants.py").read_bytes()))
        for ext, text in (("js", script), ("html", page.replace(source, script, 1))):
            digest = capture.sha(text.encode())
            obs[ext+"_sha"] = digest
            obs[ext] = f"{name}-{digest[:16]}.{ext}"
            checks.save(OUT/obs[ext], text.encode())
        jobs[name] = checks, obs
    evidence = control | run_group(OUT, jobs, max_workers=1)
    images = pixels(clear), pixels(probe)
    results = {}
    links = []
    for name, item in evidence.items():
        expected = page.replace(source, scripts[name], 1).encode()
        checks.verified(OUT/item.result["html"], capture.sha(expected))
        row = measure(item.result, *images)
        if name.endswith("-light"):
            light = pixels(evidence["probe-light"].result)
            row["mae_light_probe"] = round(float(np.abs(pixels(item.result)-light).mean()), 6)
        shader = difflib.unified_diff(terrain_shader(source), terrain_shader(scripts[name]), n=0)
        row["shader_added"] = sum(line.startswith("+") and not line.startswith("+++") for line in shader)
        diff = list(difflib.unified_diff(source.splitlines(), scripts[name].splitlines(), n=0))
        row["hunks"] = sum(line.startswith("@@") for line in diff)
        row["added_lines"] = sum(line.startswith("+") for line in diff[2:])
        results[name] = row
        links.append(f'[{name}]({row["png"]})')
    packet = prepare_review(OUT, "dust-"+"-".join(names), evidence, required=set(jobs)|set(control),
                            instructions="Review against PROTOCOL.md, including controls. "+" ".join(links))
    print(packet)
    report = dict(runtime=runtime, frames=results)
    print(workflow.record(OUT, "results", report))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    OUT = Path(sys.argv[1])
    names = ["A", "B", "C"]
    if sys.argv[2:] != ["--first"]:
        names.extend(["B16", "BC16", "probe-light", "BC16-light"])
    compare(names)
