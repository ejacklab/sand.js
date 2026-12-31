"""Materialize independent variants from one verified source. Keep mutable decisions outside the check keys."""
import importlib
from pathlib import Path
import platform
import subprocess

from catalog import CATALOG
from capture import sha
import checks

ROOT = Path(__file__).resolve().parent
JS = "dc012aba3c399202cea1c1706d35805b472e32c019d2d6375c5d6524ef7972b4"
HTML = "39eaf890831e67228afc02af5fe251329fe314fce642a0fa56da9657f4a1839a"


def study():
    js = checks.verified(ROOT.parent / "study.js", JS).decode()
    page = checks.verified(ROOT.parent / "Sand-Study-01.html", HTML).decode()
    if page.count(js) != 1:
        raise ValueError("Cannot identify original study")
    return js, page


def run_selections(selected, out, render):
    if not selected:
        return {}

    from srr import run_group

    source, page = study()
    out.mkdir(parents=True, exist_ok=True)
    shared = dict(out=str(out), node=subprocess.check_output(["node", "--version"], text=True).strip(),
                  python=platform.python_version(), source=JS, template=HTML)
    if render:
        from capture import environment
        shared["runtime"] = environment()

    def job(name, script, **extra):
        obs = dict(shared, id=name, **extra)
        for ext, content in (("js", script), ("html", page.replace(source, script, 1))):
            data = content.encode()
            obs[ext+"_sha"] = sha(data)
            obs[ext] = f"{name}-{sha(data)[:16]}.{ext}"
            checks.save(out / obs[ext], data)
        return checks, obs

    def execute(jobs):
        evidence = run_group(out, jobs, max_workers=1 if render else 2)
        for name, item in evidence.items():
            obs = jobs[name][1]
            for ext in ("js", "html"):
                checks.verified(out / obs[ext], obs[ext+"_sha"])
            if render:
                checks.verified(out / item.result["png"], item.result["png_sha"])
        return evidence

    evidence = execute({"baseline": job("baseline", source)})
    reference = {}
    if render:
        result = evidence["baseline"].result
        reference = {"reference": {"file": result["png"], "sha": result["png_sha"]}}
    jobs = {}
    for item in selected:
        name = item["id"]
        module = importlib.import_module("modules." + CATALOG[name][0])
        amount = float(item.get("amount", .5))
        script = module.apply(source, amount)
        if script == source:
            raise ValueError(f"No edit produced by {name}")
        jobs[name] = job(name, script, amount=amount,
                         module_sha=sha(Path(module.__file__).read_bytes()),
                         common_sha=sha((ROOT/"modules/common.py").read_bytes()), **reference)
    evidence.update(execute(jobs))
    return evidence
