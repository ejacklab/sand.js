# D3-01 · When does dust help?

**Leave clear air on Study 01.** The warm veil in the hollow is visible, but the original scene has no established airborne dust source. At maximum loading every variant loses too much rim-to-hollow contrast, even after correcting light leakage. For an intentionally dusty, stationary scene with narrow blockers and a low fixed sun, try the horizon plus incident extinction at quarter strength first. The evidence supports better shadow transport in a controlled model. It cannot establish a photographic match.

[Protocol](PROTOCOL.md) · [Physics and primary sources](SOURCES.md) · [Independent review](REVIEW.md) · [Frame measurements](results.json) · [Numerical measurements](profile.json)

![Native crops of the same hollow and upper rim under all nine conditions](crops.png)

Each panel shows x 422–854 and y 218–466 at native pixels before page scaling. Compare the depth of the dark hollow below the bright bank. The last two panels share the lower dust amount. Other dusty panels use 1. Full frames regenerate locally from the pinned study.

## Split

The [unchanged probe](../../modules/d3_01_volumetric.py) integrates eight receiver-to-eye segments up to world height 50. Each queries elevation at 12, 42 and 120 units toward the sun. A blocker between those positions can light a region that should be shadowed. A midpoint can misestimate the amount of dust, and a perfectly transmitted incident beam can brighten even a correctly visible sample too much.

A research agent investigated transport models and original implementations. A separate implementation agent built [three independent edits](variants.py) of the probe. The lead chose the protocol, ran the controls, numerical model and captures, then selected follow-ups. An independent reviewer checked the results. No Module 02 or 03 changes, surface relighting or engine changes enter these comparisons.

## Run

The [control plan](plan.json) requests only D3-01. The [driver](run.py) reuses the D3 control checks, then submits separate jobs through SRR with the same checker, baseline digest and browser. The first wave changes one term at a time. A integrates density, B replaces sparse visibility with a horizon, C attenuates sunlight reaching the dust. The follow-up doubles B's view samples, then adds C to B16. The lighter pair tests whether the contrast loss warrants reducing density. See the [decision record](PROTOCOL.md).

All nine runs use the same 2304 × 2560 surface, seed 83704216, camera at pitch 0.40 and distance 5400, sun direction proportional to (1, 0.29, −1), initial focus 0.352 and 2048 × 1152 output. Software WebGL 2 via Chromium 156.0.8078.79 and SwiftShader, Python 3.12.14, Node 24.22.3, base commit 417d63fb5a. The original clear frame reproduces the [pilot's](../../PILOT.md) hollow and rim means.

### D3 · What changed in the frame?

| Variant | Hollow mean | Contrast | Rim RMS | RGB MAE vs clear | vs matched probe |
| --- | ---: | ---: | ---: | ---: | ---: |
| Clear | 33.55 | 83.47 | 13.10 | 0 | — |
| Probe | 43.81 | 73.10 | 12.87 | 2.230 | 0 |
| A | 43.81 | 73.10 | 12.87 | 2.230 | 0.001 |
| B | 42.97 | 73.86 | 12.88 | 2.147 | 0.097 |
| C | 42.77 | 74.07 | 12.88 | 2.115 | 0.277 |
| B16 | 42.76 | 74.05 | 12.88 | 2.136 | 0.127 |
| BC16 | 41.89 | 74.85 | 12.89 | 2.043 | 0.378 |
| Probe 0.25 | 36.75 | 80.26 | 13.04 | 0.627 | 0 |
| BC16 0.25 | 36.29 | 80.68 | 13.05 | 0.583 | 0.063 |

Display luma uses 0.2126 R + 0.7152 G + 0.0722 B on 8-bit channels. Both patches use x [515,770). Rim y [245,285), hollow y [350,400), top-left origin. Contrast subtracts hollow mean from rim mean. RMS measures adjacent horizontal luma differences on the rim. RGB mean absolute error covers all channels and pixels. All frames had 0% clipping. The raw JSON's mae_probe always compares to full dust. The last two rows here use mae_light_probe.

The bright grains survived even when the hollow lost much of its texture. Its luma standard deviation fell from 8.47 to 5.14 under the full probe. BC16 at 0.25 restored it to 7.36. B16 differed from B by 0.0655 RGB levels and BC16 from B16 by 0.2540. No distinct shaft or broad band is clear in these crops. Small RGB changes alone cannot establish preference.

### Where does the probe leak?

![The original probe shows isolated dips while the horizon tracks the gradual shadow](ridge.png)

The ordinate is in-scatter per unit incident radiance. The white reference nearly covers BC16. A overlaps the original probe and is omitted for clarity.

[transport.py](transport.py) is an independent float64 cross-section, separate from the textured renders. Hold the central view direction and sun fixed. Take 241 camera rays at successive x cells on a flat bed at −40. A ridge at height 20 occupies cells 250–253 and extends infinitely in z. This intentionally difficult blocker isolates sampling failures. It says nothing about their frequency across Study 01.

The reference checks every downstream vertex and integrates 1,024 view steps with both path extinctions, retaining the same ±2 soft transition and phase function. Halving reference steps changes mean absolute scatter by 2.08 × 10⁻⁸ at amount 1. For the table, error is mean absolute in-scatter error per unit incident radiance. Jump is the maximum absolute first difference of the signed error across adjacent rays. Smaller jumps indicate less sampling discontinuity. The reference shares B's discrete grid model and C's incident transport assumptions.

| Amount 1 | Error × 10⁶ | Jump × 10⁶ | Missed shadows |
| --- | ---: | ---: | ---: |
| Probe | 6,721 | 14,705 | 92.7% |
| A | 6,723 | 14,671 | 92.7% |
| B | 1,708 | 309 | 0% |
| C | 4,008 | 12,026 | 92.7% |
| B16 | 1,624 | 117 | 0% |
| B32, numerical only | 1,604 | 34 | 0% |
| BC16 | 123 | 91 | 0% |

A removes a transmission error of only 0.0000217 on this ray. Its negligible image change does not warrant extra arithmetic. B fixes 406 of 438 blocked midpoints missed by the probe. A miss means visibility ≥ 0.5 where the dense vertex scan at the same midpoint gives < 0.5. B16 reduces the residual jump, but even B32 leaves a large bias in lit dust. C alone cuts the fully lit end's absolute error from 0.002865 to 0.000069 while retaining the sparse shadow failure. Adding C to B16 reduced overall error by 92% versus B16. At quarter strength the paired probe and BC16 errors are 0.001528 and 0.000040. All models return unit transmission and zero scatter with dust off. The false-lit fraction measures geometry alone, even at zero.

### D1 and D2 · What did it cost?

| Variant | Capture s | Max shadow reads per fragment | Changed regions | Added fragment lines | Extra texture |
| --- | ---: | ---: | ---: | ---: | ---: |
| Clear | 19.45 | 0 | 0 | 0 | — |
| Probe | 19.51 | 24 | 2 | 24 | — |
| A | 29.87 | 24 | 2 | 29 | — |
| B | 20.65 | 8 | 5 | 22 | R32F |
| C | 20.68 | 24 | 2 | 29 | — |
| B16 | 22.48 | 16 | 5 | 22 | R32F |
| BC16 | 24.63 | 16 | 5 | 27 | R32F |
| Probe 0.25 | 22.95 | 24 | 2 | 24 | — |
| BC16 0.25 | 23.99 | 16 | 5 | 27 | R32F |

One cold page capture per variant includes terrain construction, shader compilation, rendering, readback and PNG export. The nearly identical probe workloads differ by 3.44 seconds. No GPU speed ranking, median or p95 follows from these samples. C adds one exponential per view sample. B trades reads for a 5,898,240-cell CPU pass and upload, 22.5 MiB each for the array and texture before driver overhead. Rebuild after elevation or sun changes. The added texture needs one binding and disposal. Changed regions count zero-context diff hunks against study.js. Added fragment lines include comments and declarations. These proxies describe edit surface, without measuring agent success rates.

## Review and recommendation

Keep the original off for clear scenes and whenever maintaining hollow detail matters more than a speculative veil. For a dusty shot with no narrow blockers, the quarter-strength probe cleared the same image guards with less integration work. Prefer BC16 at 0.25 for testing shafts behind narrow stationary blockers if the extra memory fits. The profile favors it, but the lighter pair looks nearly identical here. Defer production adoption until matched real dust, changing light or camera and target-device timings are available. Dense storms, moving individual sand grains and multiple scattering remain outside the validated regime.

## Reproduce

From the [D3 directory](../../README.md), install its pinned render dependencies, browser and private SRR revision separately as documented there. No SRR code or checkpoints are distributed here. Use a fresh output folder if the platform changes.

```sh
r=research/d3-01-volumetric-lighting
out=.runs/dust
mkdir -p "$out"
python -B -m unittest discover
python -B "$r/test_dust.py"
OPENBLAS_NUM_THREADS=1 python -B "$r/transport.py"
python -B "$r/plot.py" "$out/ridge.png"
python -B workflow.py run "$r/plan.json" --render --out "$out"
python -B "$r/run.py" "$out" --first
python -B "$r/run.py" "$out"
```

The last command prints the review packet and results path, followed by the data. Pass that results path to `python -B "$r/compare.py" PATH` to validate all nine PNG digests and build crops.png beside the captures. Keep the same working directory and one writer. Checkpoint replays verify existing evidence without retiming. The recorded packet suffix in the review identifies this local run only.
