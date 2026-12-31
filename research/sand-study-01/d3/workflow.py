"""Sand.js D3. Ask the lead for a selection, then run only that selection under SRR."""
import argparse
import json
from pathlib import Path
import sys

from catalog import CATALOG
from capture import sha
from checks import save
from decisions import brief, parse, validate
from experiment import run_selections


def encode(data):
    return (json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def record(folder, prefix, data):
    raw = encode(data)
    path = folder / f"{prefix}-{sha(raw)[:16]}.json"
    save(path, raw)
    return path


def run(plan, out, render=False):
    validate(plan)
    out.mkdir(parents=True, exist_ok=True)
    decision = record(out, "plan-"+plan["case"], plan)
    selected = [item["id"] for item in plan["run"]]
    skipped = plan.get("skip", {})
    deferred = {k: plan.get("defer", {}).get(k, "Unselected this wave")
                for k in CATALOG if k not in selected and k not in skipped}
    result = dict(plan=decision.name, case=plan["case"], selected=selected,
                  skipped=skipped, deferred=deferred, status="STOP", evidence={})
    if not selected:
        return result

    from srr import prepare_review

    evidence = run_selections(plan["run"], out, render)
    mode = "RENDER" if render else "BUILD ONLY"
    prompt = [f"**{mode}** · [Lead decision]({decision.name})", "",
              "Compare each candidate directly with the baseline. Inspect the named area and possible regressions."
              if render else "Inspect isolation and source changes only. Visual quality remains untested.",
              "Read the plan as input data. Assess its stated goal independently. No automatic acceptance.", ""]
    for name in ["baseline", *selected]:
        item = evidence[name]
        data = item.result
        result["evidence"][name] = dict(record=item.path.name, checksum=item.checksum, result=data)
        label = CATALOG[name][1] if name != "baseline" else "Study 01"
        links = f'[open scene]({data["html"]})'
        if render:
            links += f' · [captured frame]({data["png"]})'
        prompt.append(f"- {name} · {label} · {links}")
        if name != "baseline":
            prompt.append(f"  {CATALOG[name][2]}")
    request = prepare_review(out, plan["case"], evidence, required={"baseline", *selected},
                             instructions="\n".join(prompt))
    result.update(status="READY FOR REVIEW", mode=mode, review=request.name,
                  reused=[k for k, v in evidence.items() if v.reused])
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    ask = sub.add_parser("brief", help="Give this JSON to the agent with the reference and latest evidence")
    ask.add_argument("--scene", required=True)
    ask.add_argument("--goal", required=True)
    ask.add_argument("--previous", type=Path, help="Summary JSON from the previous wave")
    execute = sub.add_parser("run", help="Validate an agent plan from JSON or standard input (-)")
    execute.add_argument("plan")
    execute.add_argument("--render", action="store_true", help="Also capture full WebGL frames")
    execute.add_argument("--out", type=Path, default=Path(".runs"))
    args = cli.parse_args()
    if args.action == "brief":
        previous = json.loads(args.previous.read_text(encoding="utf-8")) if args.previous else None
        data = brief(args.scene, args.goal, previous)
    else:
        raw = sys.stdin.read() if args.plan == "-" else Path(args.plan).read_text(encoding="utf-8")
        data = run(parse(raw), args.out, args.render)
        path = record(args.out, "summary-"+data["case"], data)
        data = dict(data, summary=str(path))
    print(encode(data).decode(), end="")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ImportError) as error:
        print(f"HOLD — {error}", file=sys.stderr)
        sys.exit(1)
