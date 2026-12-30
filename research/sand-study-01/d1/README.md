# D1 · Computation usage on Sand Study 01

[Measured results](evidence/summary.md) · [Per-trial CSV](evidence/trials.csv) · [Raw measurements and image checks](evidence/results.json) · [Technique selection and sources](methods.md)

**Question** — Which single change reduces the work of [Sand Study 01](../README.md), and does the same camera view still match pixel for pixel?

The control is the [committed HTML at dd8e8bb](https://github.com/ejacklab/sand.js/blob/dd8e8bbb3565c036a825dbd7cc6691a956b7132a/research/sand-study-01/Sand-Study-01.html). Run one case at a time using a fresh Chromium process for each launch. Keep the seed, focal positions, camera, final 2048 × 1152 canvas and Three.js revision unchanged. Only in-memory HTML copies are varied.

| Case | Single intervention | Primary CPU measurement |
| --- | --- | --- |
| baseline | Original HTML, verified by SHA-256 | Both phases |
| cull | Discard whole tiles outside the camera before drawing | First render |
| scale | Reduce the internal render scale from 1.48 to 1.00 | First render |
| samples | Reduce the spiral blur from 52 taps to 26 | Refocus |

## Recorded outcome

**Advance tile culling to a hardware test.** Across three matched rounds it removed 118 of 360 tiles and reduced first-render CPU by 12.9%, 15.3% and 20.0%. All 12 compared images matched exactly. Across one render and three focus changes, the median paired saving was 11.9% CPU and 9.4% elapsed time. Culling runs once, so changes in refocus timing should be treated as measurement variation.

**Retain the original scale and sample count for now.** Scaling cut median initial peak RSS from 644.4 to 614.5 MiB, but its CPU results varied and every compared image changed. Using 26 blur taps saved 48.9% median paired CPU on refocus. Its overall sequence cost rose in two of three runs, and all its images changed. Neither change meets the same-image comparison.

These findings cover this camera, seed, software renderer and action sequence. This branch contains the experiment only. The study and engine remain unchanged.

## Workflow

1. Read [plan.json](plan.json) and check the control hash. Reject duplicate cases, out-of-range values and ambiguous code edits.
2. Generate every candidate independently from the control. Build a sequential queue. Reverse the second round and rotate the next pair to reduce order effects.
3. Start Chromium, create a page and measure loading the HTML through the first synchronous WebGL pixel read. Record the initial capture outside timing.
4. Dispatch each configured focus event separately. Read back one pixel after every change, then save its full PNG outside the measurement. Stop on a failed render or missing response. Record per-action samples, not just averages.
5. Verify the input, environment and captures. Compare each trial to the same round's control. Report CPU, elapsed time, sampled memory, geometry counts and pixel differences side by side. The file hashes and raw observations are retained even when a variant offers no benefit.

The first round was bootstrapped with the same Python probe, starting with the untouched baseline. The controller adopted those completed records by verifying the HTML hashes, focus positions, captures and environment, then ran the remaining rounds. A fresh invocation runs all rounds directly.

## Run locally

Run these commands in this directory. Tested on Linux x86-64 with Python 3.12.16, Chromium 158.0.8127.0 and SwiftShader. Windows users can use WSL2. The browser must support software WebGL 2. The workflow runs local code and needs no service credentials.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m unittest -v test_workflow
python verify.py
python workflow.py --dry-run
python workflow.py --out runs
```

Pass `--chromium /path/to/chromium` or set `CHROMIUM` to use an existing binary. The recorded runs used a local headless Chromium executable. Other versions may produce different pixels and absolute times. Keep the same browser and machine within a comparison. Leave enough space for the captures, roughly 250 MiB with the supplied plan.

- Open `runs/D1-Sand-Study.html` locally for the interactive report. The same directory contains the Markdown summary, CSV, JSON, per-launch records and PNGs.
- Resume an interrupted queue with `python workflow.py --out runs --resume`. A changed plan or probe requires a fresh output directory. Incomplete folders are preserved under a new name.
- Recalculate from local PNGs with `python analyze.py runs`. To rebuild the report from the archived measurements alone, run `python report.py evidence`. The archive retains PNG hashes and measured errors. Rerun the benchmark for the individual candidate frames.
- Export the exact standalone inputs with `python workflow.py --export --out exports`. Open any HTML file locally. No Three.js rebuild is required.

## Change the experiment

Copy [plan.json](plan.json), then pass the copy with `--plan next.json --out next-run`. Keep only the entries to test. Give each a unique name and set its target to `initial` or `focus_median`. Add parameter values as separate cases, such as two blur counts. The control is inserted automatically. The controller does not combine winners or overwrite the original study.

| Setting | Meaning |
| --- | --- |
| rounds | Number of independent launches per case |
| positions | Vertical positions from 0 at the top to 1 at the bottom, in order |
| minimum_cpu_gain_pct | Configurable screening margin. The recorded example uses 5% |
| cull | Camera visibility test for the pinned study's 360 tiles |
| scale | Internal scale from 0.5 up to, but excluding, 1.48 |
| samples | Integer blur count from 1 to 51 |

The controller is specific to this fixed scene. Adding an algorithm family requires a small code change in [variants.py](variants.py) and updating the work estimator and report labels. The existing three can be selected and tuned in JSON. No arbitrary executable expressions are accepted from the plan.

## Interpret the evidence

**CPU time** adds user and system time across the Chromium process tree. Simultaneous work on several cores can exceed wall time. **Elapsed time** covers the browser operation through a [blocking readPixels call](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices#avoid_blocking_api_calls_in_production). The start includes page setup, shader compilation and automation overhead after the fresh blank page is ready. Refocus measures a single pointer event through the readback. Browser launch, PNG encoding, file writes and the interval between events are excluded. The console's submission timing is diagnostic only.

**Memory** is the largest sum of resident process sizes sampled about every 100 ms plus endpoints. This includes shared pages, may miss short peaks and can retain previous screenshot buffers during refocus. Short-lived processes can fall between samples. This is not GPU memory. No physical GPU duration, mobile frame rate, power or energy claim follows from SwiftShader.

**Paired calculation** — For each cost and round compute `100 × (control − trial) / control`. First reduce the focus actions to a median per launch. Then report the median paired saving across rounds, the individual values and the absolute cost medians. The full sequence separately totals one initial render plus all configured actions. It uses maximum sampled RSS. The three different focus positions are never treated as three independent launches.

**Decision** — Flag lower CPU only for at least three rounds, lower target CPU in every pair and a median saving meeting the configured margin. Use the inverse for higher CPU. Remaining comparisons are exploratory or inconclusive. The margin is an experiment setting, not a product requirement or a statistical significance test. The host can vary in speed. The two non-target phases and memory measurements remain visible.

**Image check** — Test the initial view and every focus position. For PNGs with different hashes, compare decoded RGB channel values and require matching alpha. Report changed pixels, mean absolute channel error, root mean square error and maximum channel error. This detects differences without imposing a subjective quality threshold. A changed image does not prove a perceptible loss. No image data from the reference photograph is used.
