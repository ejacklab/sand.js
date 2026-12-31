"""Run from this directory. Keep full precision artifacts in a private state folder."""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys

import numpy
import PIL
import scipy
from srr import run_group, prepare_review

import measure
import passes
import render
import snap
from resolve import MODES
from terrain import init_gl, gl, egl, D3
from experiment import study
from capture import sha

HERE = Path(__file__).resolve().parent
DRAWS = ("eye", "half", "full", "window")
MODES_REQUIRED = {"dry", "legacy-off", "legacy", "wet", "sky", "mirror", "rough",
                  "reference", "rough-reference", "narrow", "narrow-reference",
                  "guarded", "guarded-reference", "cropped"}


def checked(state, jobs):
    """A named directory belongs to one job version. Refuse stale or partial inputs."""
    for name, (checker, observations) in jobs.items():
        path = state / name
        if name == "metrics":
            path = state / "results.json"
        if not path.exists():
            continue
        records = [p for p in state.glob(name+"-*.json")
                   if len(p.stem) == len(name)+17]
        if len(records) != 1:
            raise ValueError(f"Incomplete or ambiguous evidence for {name}. Choose fresh state.")
        prior = json.loads(records[0].read_text())["inputs"]
        if (prior["observations"] != observations or prior["check"] != name
                or prior["source_sha256"] != passes.digest(Path(checker.__file__))):
            raise ValueError(f"Inputs changed for {name}. Preserve this run and choose fresh state.")
    evidence = run_group(state, jobs, max_workers=1)
    for name, item in evidence.items():
        if name == "snap":
            for file,key in (("frame.png","frame_sha256"), ("water.glsl","shader_sha256")):
                if passes.digest(state/name/file) != item.result[key]:
                    raise ValueError(f"Changed filter comparison {file}")
        elif name != "metrics":
            for file, expected in item.result.items():
                if passes.digest(state/name/file) != expected:
                    raise ValueError(f"Changed artifact {name}/{file}. Use fresh state.")
        print(name, "REUSE" if item.reused else "PASS", flush=True)
    return evidence


def draws(state, pitch):
    source, html = study()
    files = [HERE/"terrain.py", D3/"modules/d3_03_planar_reflection.py", D3/"modules/common.py"]
    display, context = init_gl()
    runtime = [gl.glGetString(key).decode() for key in (0x1F01, 0x1F02)]
    egl.eglMakeCurrent(display, None, None, None)
    egl.eglDestroyContext(display, context)
    egl.eglTerminate(display)
    obs = dict(renderer=runtime, numpy=numpy.__version__, source=sha(source.encode()),
               html=sha(html.encode()), files={p.name: passes.digest(p) for p in files},
               pitch=pitch, system=platform.platform(), python=platform.python_version(),
               node=subprocess.check_output(["node", "-v"], text=True).strip())
    return checked(state, {k: (passes, dict(obs, kind=k, directory=str(state/k))) for k in DRAWS})


def checked_snap(state, inputs, evidence):
    observations = dict(inputs, reference=evidence["reference"].checksum)
    result = checked(state, {"snap": (snap, observations)})
    return result


def compare(state, pitch):
    evidence = draws(state, pitch)
    code = {f: passes.digest(HERE/f) for f in
            ("water.glsl", "resolve.py", "optics.py", "terrain.py", "passes.py")}
    inputs = dict(pillow=PIL.__version__, scipy=scipy.__version__, pitch=pitch,
                  state=str(state), code=code, draws={k:v.checksum for k,v in evidence.items()})
    jobs = {name: (render, dict(inputs, mode=name)) for name in ["dry", *MODES]}
    evidence.update(checked(state, jobs))
    required = set(DRAWS) | MODES_REQUIRED
    print(prepare_review(state, "pool", evidence, required=required,
          instructions="Read PROTOCOL.md. Inspect frame.png in each mode folder at identical zoom. "
                       "Challenge the bank placement and compare the dry region. State limitations."))
    observations = dict(inputs, dependencies={k:v.checksum for k,v in evidence.items()},
                        direct=passes.digest(HERE/"original.py"),
                        published=passes.digest(D3.parent/"Sand-Study-01.png"))
    evidence.update(checked(state, {"metrics": (measure, observations)}))
    report = state/"results.json"
    content = json.dumps(evidence["metrics"].result, indent=2, sort_keys=True, allow_nan=False)+"\n"
    if report.exists():
        if report.read_text() != content:
            raise ValueError("Exported results changed. Use fresh state.")
    else:
        report.write_text(content)
    evidence.update(checked_snap(state, inputs, evidence))
    links = " · ".join(f"[{name}]({name}/frame.png)" for name in jobs)
    print(prepare_review(state, "comparison", evidence, required=required | {"metrics", "snap"},
          instructions="Recompute geometry and one optical result from raw records. Inspect the frames, "
                       "controls and edge profiles. Report PASS, FAIL or BLOCKED with limitations.\n\n"
                       + links + " · [snap](snap/frame.png)\n\n[Measurements](results.json)"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("pitch", type=float, nargs="+", choices=(.25, .4, .65))
    args = parser.parse_args()
    for pitch in args.pitch:
        compare(args.state.resolve()/str(pitch), pitch)
