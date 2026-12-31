"""Replay a selected wave for Module 04 only. One serial renderer, hashed artifacts."""
import argparse
import json
import platform
import subprocess
from importlib.metadata import version
from pathlib import Path

from setup04 import D3, HERE, PBR
from capture import sha
from checks import save, verified
from experiment import JS, HTML
from decisions import parse
from srr import prepare_review, run_group
from replay import ANGLE
from render import source
import frames
from variants import CASES, MORE, WEATHER, SINGLE


def environment():
    paths = [HERE/n for n in ("render.py", "terrain.py", "scene.cjs", "dune.vert", "dune.frag",
                               "PROTOCOL.md", "setup04.py")]
    paths += [D3/n for n in ("capture.py", "checks.py", "experiment.py", "modules/common.py",
                              "modules/d3_04_atmosphere.py", "modules/d3_01_volumetric.py",
                              "modules/d3_05_dof.py")]
    paths += [PBR/"replay.py", PBR/"scene.cjs"]
    return dict(source=JS, page=HTML, python=platform.python_version(), system=platform.platform(),
                node=subprocess.check_output(["node", "-v"], text=True).strip(),
                packages={p: version(p) for p in ("numpy", "pillow")},
                libraries={p: sha((ANGLE/p).read_bytes()) for p in
                           ("libEGL.so", "libGLESv2.so", "libvk_swiftshader.so")},
                helpers={str(p.relative_to(D3)): sha(p.read_bytes()) for p in paths})


def selected(wave):
    scenes = ("study", "dunes")
    if wave == "controls":
        return [(s, "normal", n) for n in CASES[:3] for s in scenes]
    if wave == "models":
        return [(s, "normal", n) for n in CASES for s in scenes]
    if wave == "refine":
        return [("dunes", "normal", n) for n in ("clear", "layer", "directional", *MORE)]
    if wave == "weather":
        return [("dunes", "normal", n) for n in
                ("clear", "uniform", "angled", "directional", *WEATHER)]
    if wave == "simplify":
        return [("dunes", "normal", n) for n in
                ("clear", "directional", "directional5", "directional50", *SINGLE)]
    if wave == "interactions":
        return [("study", c, n) for c in ("normal", "dust", "lens") for n in ("clear","probe50")]
    raise ValueError(wave)


def run(folder, wave):
    plan = parse((HERE/"plan.json").read_text())
    if [item["id"] for item in plan["run"]] != ["D3-04"]:
        raise ValueError("D3-04 only")
    folder.mkdir(parents=True, exist_ok=True)
    env = environment()
    cases = selected(wave)
    if any(s == "dunes" for s, _, _ in cases):
        bed = subprocess.check_output(["node", HERE/"scene.cjs"])
        save(folder/"bed.bin", bed)
        bed_digest = sha(bed)
        del bed
    evidence, results = {}, {}
    prompt = [plan["goal"], "Inspect near texture, distant contrast, the sky edge and an outside control.",
              "Recompute a metric, challenge one regression and report PASS, FAIL or BLOCKED."]
    required = {"-".join(case) for case in cases}
    for scene, control, name in cases:
        key = f"{scene}-{control}-{name}"
        ref = f"{scene}-{control}-clear"
        script = source(scene, name, control).encode()
        path = key+(".js" if scene == "study" else ".frag")
        save(folder/path, script)
        inputs = {path: sha(script)}
        extra = []
        if scene == "dunes":
            inputs["bed.bin"] = bed_digest
            if name == "clear":
                extra.append("distance.npy")
        elif control == "normal" and name in ("clear", "probe50"):
            extra.append(name+"-raw.png")
        if name != "clear":
            inputs.update(evidence[ref].result["files"])
        obs = dict(env=env, scene=scene, control=control, model=name, script=path, inputs=inputs,
                   out=str(folder), png=key+".png", extra=extra)
        item = run_group(folder, {key: (frames, obs)}, max_workers=1)[key]
        for f, digest in {**inputs, **item.result["files"]}.items():
            verified(folder/f, digest)
        if name != "clear" and any(item.result[k] != evidence[ref].result[k] for k in ("scene_sha","driver")):
            raise ValueError("Mixed scene or driver")
        evidence[key] = item
        results[key] = dict(item.result, script_sha=sha(script))
        prompt.append(f"- [{key}]({key}.png) · [source]({path})")
        print(key, "reuse" if item.reused else "render", item.result["seconds"], flush=True)
    review = prepare_review(folder, wave, evidence, required=required, instructions="\n".join(prompt))
    report = dict(wave=wave, environment=env, results=results, packet=review.name)
    save(folder/(wave+".json"), (json.dumps(report, indent=2)+"\n").encode())
    print(review)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wave", choices=["controls","models","interactions","refine","weather","simplify"])
    parser.add_argument("--out", type=Path, default=Path("../../.runs/air-final"))
    args = parser.parse_args()
    run(args.out, args.wave)
