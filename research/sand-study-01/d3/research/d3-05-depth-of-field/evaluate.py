"""Complete the selected wave and build a review packet with results and linked captures."""
import argparse
import json
from pathlib import Path

from srr import prepare_review, run_group
import run
import analysis_checks
from trials import digest, KEYS, REFERENCES, tag

TASKS = ("picking","phase","texture_test","scale","closeup","score","interaction")


def evaluate(out,cache,refs):
    evidence = run.run(out,cache,refs)
    links = " · ".join(f"[{k}]({k}/352-32.png)" for k in KEYS)
    dependencies = {k:v.checksum for k,v in evidence.items()}
    for task in TASKS:
        obs = dict(folder=str(out),task=task,cache=str(cache),refs=str(refs),
                   dependencies=dependencies,source=digest(Path(task+".py")),
                   score=digest(Path("score.py")),chart=digest(Path("chart.py")))
        for old in out.glob(task+"-*.json"):
            if len(old.stem)==len(task)+17:
                previous = json.loads(old.read_text())["inputs"]
                if (previous["observations"]!=obs or
                        previous["source_sha256"]!=digest(Path(analysis_checks.__file__))):
                    raise ValueError("Changed analysis. Use fresh state.")
        item = run_group(out,{task:(analysis_checks,obs)})[task]
        for path,expected in item.result.items():
            if digest(out/path)!=expected:
                raise ValueError(f"Evidence changed {path}")
        evidence[task] = item
        print(task,"REUSE" if item.reused else "PASS",flush=True)
    required = {"cache","chart",*KEYS,*TASKS,*["ref-"+tag(*case) for case in REFERENCES]}
    prompt = ("Read PROTOCOL.md. Challenge the edge and point conclusions. Inspect equal zoom frames, "
              "the macro and a control. State limitations and independent verdicts.\n\n"+links+
              "\n\n[Metrics](results.json) · [Charts](charts/chart.json) · [Picking](picking.json) · [Edge positions](phase.json) · [Stripes](texture.json) · "
              "[Refocus](interaction.json) · [Scale](scale/scale.json) · [Macro](closeup/closeup.json)")
    print(prepare_review(out,"focus",evidence,required=required,instructions=prompt))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out",type=Path)
    cli.add_argument("--cache",type=Path)
    cli.add_argument("--refs",type=Path)
    args = cli.parse_args()
    evaluate(args.out.resolve(),(args.cache or args.out/"terrain").resolve(),
             (args.refs or args.out/"pupil").resolve())
