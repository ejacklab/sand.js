# D3 · Sand quality experiments

The AI lead selects any subset of [12 rendering techniques](modules/), including none. Each experiment starts from the same [Study 01 scene](../study.js). Python builds independent variants and SRR records the evidence for review. The original scene stays unchanged.

[Design and module guide](DESIGN.md) · [Instructions for the AI lead](AI_LEAD.md) · [Two shadow trials](PILOT.md)

## Explore the modules

Run these commands from `research/sand-study-01/d3` with Python 3.12. You can inspect the menu, apply individual techniques and run WebGL smoke tests without SRR.

```sh
python workflow.py brief --scene "Dry sand in low sun" --goal "See grains without flattening the hollow"
```

For a single experiment, apply its function to the pinned source. This example creates a standalone preview of directional skylight in the ignored output directory.

```python
from pathlib import Path
from experiment import study
from modules.d3_11_skylight import apply

source, page = study()
candidate = apply(source, 0.55)
out = Path(".runs")
out.mkdir(exist_ok=True)
(out / "skylight.html").write_text(page.replace(source, candidate, 1), encoding="utf-8")
```

## Run an agent plan

Use Node.js on PATH for syntax checks. The workflow needs a separate installation of [SRR 0.1.0](https://github.com/ejacklab/srr/tree/0c0271ca9ef1e723986dc93d0513c0db8c5d0516) from a private checkout. Use an active Python virtual environment and replace the example path with your local checkout.

```sh
python -m pip install /path/to/srr
python workflow.py run plans/fill.json
python workflow.py run plans/stop.json
python -B -m unittest discover -v
```

Give the brief, reference and latest evidence to the AI lead. The example plans replay choices from the pilot. For a new decision the agent writes a JSON plan or sends JSON to `python workflow.py run -` over standard input. The caller supplies the agent. A build-only run checks JavaScript syntax and creates standalone HTML. It cannot establish visual quality.

## Capture real frames

Install the browser dependencies. The last command below is an optional developer check of all 12 probes on a reduced surface. It runs separately from the agent's selections.

```sh
python -m pip install -r requirements-render.txt
python -m playwright install chromium
python -B -m tests.webgl_smoke
```

With SRR installed, reproduce the two full-resolution shadow trials in a fresh output folder. The second trial reuses the baseline. Repeating either plan demonstrates checkpoint reuse.

```sh
python workflow.py run plans/fill.json --render --out .runs/pilot
python workflow.py run plans/edge.json --render --out .runs/pilot
python review_measurements.py .runs/pilot
```

Use `CHROMIUM` to select an existing Chromium executable. Rendering with software WebGL 2 can take over a minute per capture. The summary output identifies each generated review, PNG, standalone HTML and checkpoint. Pass the printed summary path to the next `brief` command with `--previous`. Give the lead the listed frames as well.

## What survives a retry

SRR saves successful checks. A failure blocks a new review packet. Repair the cause and rerun from the same working directory. Changing an amount rebuilds that candidate. Changing only a reason creates a new decision and review request while reusing unchanged work. If a record or artifact was altered, inspect it and use a clean output folder to regenerate evidence. Use one writer per output folder.

The lead can return `"run": []` to stop without generating a baseline, candidate or review. A completed render still needs visual review.
