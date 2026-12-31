"""Run SRR surface diagnostics, including checks for an accidental shuffle of marks."""
import json
from pathlib import Path
import sys

from srr import prepare_review, run_group
from run import FIRST, SEEDS, jobs_for
import grains


def audit(out, names):
    jobs = jobs_for(out, names, SEEDS)
    results = {}
    for key, (_, obs) in jobs.items():
        job = "audit_"+key
        evidence = run_group(out, {job: (grains, obs)}, max_workers=1)
        row = evidence[job].result
        results.update(evidence)
        print(key, row["exposed"], row["close_fraction"], row["neighbor_corr"], file=sys.stderr)
    for seed in SEEDS:
        baseline = results[f"audit_original_{seed}"].result
        for name in names:
            row = results[f"audit_{name}_{seed}"].result
            fields = ["marks_sha", "chips_sha", "seed", "bed_sha"]
            if name in ("probe", "shape", "mixed"):
                fields.append("center_sha")
            if any(row[k] != baseline[k] for k in fields):
                raise ValueError(f"Lost isolation {name} {seed}")
    packet = prepare_review(out, "grain-audit", results,
                            required={"audit_"+k for k in jobs},
                            instructions="Check isolation, coverage, angular bias and neighborhood statistics.")
    print(packet, file=sys.stderr)
    return {k.removeprefix("audit_"): v.result for k,v in results.items()}


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1]), FIRST+tuple(sys.argv[2:])), indent=2))
