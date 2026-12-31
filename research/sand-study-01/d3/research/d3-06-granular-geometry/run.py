"""Run named D3-06 treatments. Do not reuse a workspace after changing drivers."""
import argparse
import os
from pathlib import Path
import platform
import subprocess

from srr import run_group, prepare_review

import draw
from views import HERE, D3, replay
import variants
from capture import sha
from checks import save, verified
from experiment import study, HTML
from modules.common import replace_once

SEEDS = (83704216, 191713, 426007)
FIRST = ("original", "probe", "shape", "sort", "space")


def script_for(name, seed):
    kind, _, interaction = name.partition("-")
    source = replace_once(study()[0], "let seed=83704216;", f"let seed={seed};")
    script = variants.apply(source, kind)
    if interaction == "pbr":
        import models
        return models.apply(script, "beck15")
    if interaction:
        from modules import d3_05_dof, d3_07_granular_scattering, d3_09_occlusion
        module = dict(focus=d3_05_dof, scatter=d3_07_granular_scattering, shadow=d3_09_occlusion)
        return module[interaction].apply(script, 1.)
    return script


def jobs_for(out, names, seeds):
    node = subprocess.check_output(["node", "-v"], text=True).strip()
    files = [HERE/"views.py", replay.HERE/"scene.cjs", replay.HERE/"replay.py"]
    tools = {p.name: sha(p.read_bytes()) for p in files}
    jobs = {}
    for seed in seeds:
        for name in names:
            key = f"{name}_{seed}"
            path = out/key
            path.mkdir(parents=True, exist_ok=True)
            js = script_for(name, seed).encode()
            save(path/"study.js", js)
            full = "-" not in name
            jobs[key] = draw, dict(path=str(path), js=sha(js), html=HTML, tools=tools, node=node,
                                  python=platform.python_version(), sweep=int(full),
                                  samples=3 if full and seed == SEEDS[0] else 0)
    return jobs


def execute(out, names, seeds, wave):
    os.environ["MESA_SHADER_CACHE_DISABLE"] = "true"
    jobs = jobs_for(out, names, seeds)
    records = {}
    for key, job in jobs.items():
        records.update(run_group(out, {key: job}, max_workers=1))
        item = records[key]
        for file, digest in item.result.items():
            verified(out/key/file, digest)
        print(key, "reused" if item.reused else "rendered", flush=True)
    print(prepare_review(out, wave, records, required=set(jobs),
          instructions="Inspect each job directory's PNGs and draws.json against D3-06 PROTOCOL.md. "
          "Compare like seeds and views. Check for regressions in the hollow and on the shell."))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("wave")
    p.add_argument("names", nargs="*", default=FIRST)
    p.add_argument("--seeds", type=int, nargs="+", default=SEEDS)
    args = p.parse_args()
    execute(args.out, args.names, args.seeds, args.wave)
