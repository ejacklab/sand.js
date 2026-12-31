"""Run one D3-02 wave serially and give the independent reviewer a local packet."""
import argparse
import json
import platform
import subprocess
from difflib import ndiff
from importlib.metadata import version
from pathlib import Path

import capture
import checks
from capture import sha
from decisions import validate
from experiment import HTML, JS, ROOT, study
from srr import prepare_review, run_group

import measure
from models import CONTROLS, MODELS, apply
from replay import ANGLE, HERE


def identity():
    paths = [HERE/"scene.cjs", HERE/"replay.py", HERE/"PROTOCOL.md", Path(checks.__file__),
             Path(capture.__file__), ROOT/"modules/common.py", ROOT/"modules/d3_02_pbr.py",
             *[ANGLE/lib for lib in ("libEGL.so", "libGLESv2.so", "libvk_swiftshader.so")]]
    return dict(source=JS, page=HTML, reference=measure.REFERENCE,
                hashes={p.name: sha(p.read_bytes()) for p in paths},
                system=platform.platform(), python=platform.python_version(),
                node=subprocess.check_output(["node", "-v"], text=True).strip(),
                numpy=version("numpy"), pillow=version("pillow"))


def edits(source, script):
    changes = ndiff(source.splitlines(), script.splitlines())
    lines = [line[0] for line in changes if line[0] in "+-" and line[2:].strip()]
    return {"added": lines.count("+"), "removed": lines.count("-")}


def run(folder, case, names, question):
    source, page = study()
    plan = dict(case=case, scene="Study 01, dry low sun", goal=question,
                run=[dict(id="D3-02", why=question)])
    validate(plan)  # Scope only. This runner executes the explicit variants below.
    variants = {name: MODELS.get(name, {"probe50": 0.5, "probe100": 1.0}.get(name))
                for name in names}
    if len(variants) != len(names):
        raise ValueError("Duplicate variant")
    folder.mkdir(parents=True, exist_ok=True)
    env = identity()
    evidence, reference, summary = {}, {}, {}
    required = {"baseline", "off", *names}
    instructions = [question, "D3-02 variants: " + json.dumps(variants),
                    "Check the lip, sunlit field, hollow and a region outside them.",
                    "Challenge one failure, recompute a metric, and report PASS, FAIL or BLOCKED."]
    for name in dict.fromkeys(["baseline", "off", *names]):
        script = apply(source, name)
        js = script.encode()
        html = page.replace(source, script, 1).encode()
        stem = name + "-" + sha(js)[:16]
        checks.save(folder/(stem+".js"), js)
        checks.save(folder/(stem+".html"), html)
        if html.count(js) != 1:
            raise ValueError("Ambiguous study")
        obs = dict(env, id=name, folder=str(folder), js=stem+".js", js_sha=sha(js),
                   html_sha=sha(html), **reference)
        item = run_group(folder, {name: (measure, obs)}, max_workers=1)[name]
        data = item.result
        png = checks.verified(folder/data["png"], data["png_sha"])
        if name in ("baseline", "off"):
            reference[name] = {key: data[key] for key in ("png", "png_sha")}
        if name == "off":
            dark = measure.pixels(png)
            base = measure.pixels(checks.verified(folder/reference["baseline"]["png"],
                                                   reference["baseline"]["png_sha"]))
            summary["baseline"]["published_mae"] = summary["baseline"]["mae"]
            summary["baseline"]["published_different"] = summary["baseline"]["different"]
            summary["baseline"].update(measure.compare(base, base, dark))
        if evidence and any(data[k] != evidence["baseline"].result[k] for k in ("driver", "scene")):
            raise ValueError("Mixed renderer or scene")
        evidence[name] = item
        summary[name] = dict(data, **edits(source, script), js_sha=sha(js), record=item.path.name)
        instructions.append(f'- {name} [frame]({data["png"]}) · [page]({stem}.html)')
        print(name, "reuse" if item.reused else "captured", data.get("points"), data["raw_any"], flush=True)
    request = prepare_review(folder, case, evidence, required=required, instructions="\n".join(instructions))
    report = dict(scope=plan, variants=variants, review=request.name, environment=env, results=summary)
    checks.save(folder/(request.stem+".json"), (json.dumps(report, indent=2)+"\n").encode())
    print(request)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case")
    cli.add_argument("question")
    cli.add_argument("models", nargs="+", choices=[*CONTROLS[1:3], *MODELS])
    cli.add_argument("--out", type=Path, default=Path("../../.runs/pbr"))
    args = cli.parse_args()
    run(args.out, args.case, args.models, args.question)
