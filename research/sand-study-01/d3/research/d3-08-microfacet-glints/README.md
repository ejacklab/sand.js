# D3-08 · Which glints should survive camera movement?

**Keep the original for stills and for camera distances beyond 7,560 units.** Consider the limited elliptical filter (A1) for movement at the three tested distances with Study 01's original specular lobe. Across three distances it reduced error in the changing glint signal by 22–28% against a 64-sample reference. It also removed light. At 7,560 units it retained 75.8% of bright reference samples, barely passing the 75% screen. Two individual positions fell below it. Defer a default change and any claim of measured mineral realism.

[Step through five positions locally](compare.html) · [Original full frame](../../../Sand-Study-01.png) · [Existing filter](evidence/probe.webp) · [A1 full frame](evidence/limited.webp) · [Scientific sources and algorithms](METHOD.md) · [Protocol](PROTOCOL.md) · [Reproduce and review](VERIFY.md)

![Native crops of the lit field, magnified direct color differences, bank and shell. Changes to small flecks are easier to see in the difference column.](evidence/models.webp)

Read the second column as six times the positive RGB difference from direct glint off. The cool residuals appear where the warm base has already filled much of the red channel. They do not depict blue crystals. The third and fourth columns check the shadow and shell outside the lit field.

## Split · What produces the highlights?

The [original shader](../../../study.js#L212-L227) adds three bright terms. Only one follows the eye. We first turned each one off independently. Every control uses the published seed, shape, material, sun, camera and 52-tap lens. The captured baseline matched every one of the 2,359,296 published pixels.

| Removed from the original | Raw pixels at RGB ceiling | Mean display luma lost | Pixels losing ≥16 codes |
| --- | ---: | ---: | ---: |
| Nothing | 44,083 | 0 | 0 |
| Direct specular glint | 36,775 | 0.573 | 9,251 |
| Artistic sparkle | 43,795 | 0.020 | 0 |
| Bright mineral term | 31,579 | 3.108 | 51,703 |
| All three | 23,852 | 3.756 | 84,765 |

[Matched removal crops](evidence/attribution.webp) · [Full image measurements](evidence/frames.json) · [Control records](evidence/controls.json)

The pale mineral contribution creates much of the broad shine. The artistic sparkle has a small effect here, peaking at 13.53 luma codes. The direct lobe creates stronger, narrower flecks. Nearly 24,000 ceiling hits remain in the other lighting alone. A filter on the direct term cannot fix every bright grain. The raw count is any RGB channel at 255 before focus. No final image reached that ceiling. The terms interact through clipping and the lens, so the removal counts cannot be added.

## Run · D3 measurements

### Three initial hypotheses

We tested the [current probe](../../modules/d3_08_glints.py) at full strength. It replaces the original exponent with an average based on the variation of the normal within a pixel. Three [independent implementations](models.py) target three different mechanisms.

| Method | What it tests | Verdict on the frozen views |
| --- | --- | --- |
| Original point | One normal at the center represents the whole pixel | Reference baseline. Some bright flecks vary too quickly. |
| Glint off | A stable frame can win by losing all reflections | **FAIL**. Zero direct energy and zero bright retention. |
| Stock probe | Isotropic broadening will prevent spikes | **FAIL**. Too much light at all distances and more false spikes. |
| A · Ellipse | Preserve the axes and orientation of the normal and half-vector variation | **FAIL** on false spikes. Best initial spatial and motion errors. |
| B · Four samples | Average four extrapolated normals, mineral values and visibility values | **FAIL**. Local extrapolation created strong outliers, especially at distance. |
| C · Finite facets | Give surface cells a fixed set of reflection thresholds and fade toward the mean with distance | **FAIL**. Too much crawling nearby even against its own reference. At distance it approaches the original. |
| A1 · Limited ellipse | Bound A by the point sample to prevent unsupported brightening | **PASS** on pooled gates at each distance. A conditional motion option. |

The [protocol](PROTOCOL.md) required 10% reductions in spatial and motion error at each distance, 85–115% total red signal, ≥75% retention of bright locations, no extra false isolated spikes and lower spatial error after matching the mean. The full-frame checks protect visible points, grain texture, dark hollows and clipping. All thresholds are study decisions.

### How much change was sampling error?

We shifted the projection by ¼ terrain pixel four times, starting at zero. A second rasterization averaged 8 × 8 true subpixels, including changes in which triangle was visible. The error in motion is the root mean square (RMS) difference between the measured and reference frame-to-frame changes. A real highlight that brightens in the reference should also brighten in the candidate.

| Method | Near spatial / motion | Middle spatial / motion | Far spatial / motion | False spikes near / middle / far |
| --- | ---: | ---: | ---: | ---: |
| Original | 7.94 / 7.23 | 9.58 / 9.35 | 16.08 / 16.79 | 0 / 0 / 3 |
| Stock probe | 9.67 / 7.12 | 11.22 / 8.86 | 15.10 / 13.57 | 6 / 8 / 42 |
| A | 6.49 / 5.60 | 7.75 / 7.03 | 11.31 / 11.88 | 3 / 8 / 13 |
| B | 9.72 / 12.02 | 12.71 / 15.30 | 27.86 / 24.76 | 11 / 30 / 49 |
| C | 30.89 / 26.70 | 18.77 / 16.67 | 16.07 / 16.79 | 12 / 19 / 3 |
| **A1** | **6.10 / 5.66** | **7.34 / 7.20** | **11.03 / 12.05** | **0 / 0 / 2** |

Numbers are thousandths of linear direct red. The camera ranges were 4,050, 5,400 and 7,560 scene units. A false spike is a lone ≥0.25 sample with the supersampled reference below 0.10. C's own 64-sample pattern still gave 25.04 and 15.83 motion error near and middle in these units. The 16-to-64 sample spatial differences for the common reference were 0.35, 0.39 and 0.81. [Initial measurements](evidence/motion.json) and [follow-up measurements](evidence/follow.json) include unrounded values.

![Near, middle and far direct-light crops. Each row compares the dense reference, original, stock probe, ellipse and limited ellipse.](evidence/distance.webp)

For movement open [the five-position light strip](evidence/motion.webp), [raw color strip](evidence/encoded.webp) and [focused strip](evidence/focused.webp). The local [viewer](compare.html) runs from a checkout beside the evidence folder. The grayscale light plates use a square-root curve ending at 0.5. Numerical scores use unclipped floats.

### Was the improvement just dimming?

A increased the middle-view signal by 14.97% relative to the dense reference. Its eight extra isolated bright points all came from point values below 0.17. The [one targeted revision](FOLLOWUP.md) takes the lower of A and the original. It can reduce excessive peaks but cannot restore a reflection missed by point sampling.

| View | Spatial error reduction | Motion error reduction | Signal vs reference | Bright locations retained | Equal-mean point / A1 motion error ×1000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Near | 23.1% | 21.7% | 94.9% | 93.0% | 6.64 / 5.66 |
| Middle | 23.4% | 23.0% | 92.3% | 84.1% | 8.34 / 7.20 |
| Far | 31.4% | 28.2% | 87.8% | 75.8% | 14.25 / 12.05 |
| Second bank crop | 23.1% | 23.9% | 94.2% | 87.5% | 15.36 / 12.87 |
| Module 06 cuts, middle | 17.3% | 19.7% | 90.3% | 85.1% | 6.94 / 6.33 |

A1 beats uniform attenuation at the same mean across all five comparisons. Halving the original actually gave **lower** middle motion error than A1 (5.36 versus 7.20) while retaining only 52.8% of bright locations. The energy and retention gates reject that apparent win. The [16-sample sensitivity check](evidence/sensitivity.json) gives 77.1% far retention. With 64 samples, phases 0 and 1 reach only 73.4% each. Those endpoints sample adjacent columns and are strongly related. No claim of passing every frame or distance is warranted.

### Where does A1 lose too much light?

A [separate Mesa check](evidence/range.json) repeated the far view and moved the camera farther away. It kept the original 75% bright-sample retention and 85–115% total-signal criteria. The last view extends the far clipping plane to 18,000 to keep the patch visible.

| Distance | A1 bright samples retained | A1 signal vs reference | Pooled decision |
| --- | ---: | ---: | --- |
| 1.40× | 75.44% | 87.04% | Pass |
| 1.45× | 78.19% | 86.94% | Pass on this additional crop |
| 1.50× | 73.62% | 86.51% | Fail retention |
| 1.60× | 68.13% | 83.94% | Fail retention and signal |

At 1.60× the original also retained only 69.03%. A1 can only dim an existing reflection. It cannot recover one missed by point sampling. Use the original outside the tested range to avoid extra dimming. A new distant-view filter would need its own evidence. The [reproduction notes](VERIFY.md#distance-check-after-review) separate this check from the initial SwiftShader experiment.

### What remains after focus?

| Treatment | Raw ceiling hits | Display points ≥16 | Single-pixel groups | Peak luma gain | Sharp-bank detail |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 44,083 | 9,251 | 223 | 79.48 | 6.602 |
| Stock probe | 44,797 | 9,590 | 208 | 76.54 | 6.610 |
| A | 44,236 | 9,507 | 198 | 77.33 | 6.604 |
| B | 44,457 | 9,996 | 198 | 77.33 | 6.605 |
| C | 44,297 | 9,789 | 249 | 84.50 | 6.605 |
| A1 | 43,434 | 7,719 | 155 | 77.05 | 6.600 |

A1 retained 83.4% of displayed point pixels. Eight-connected groups fell from 1,130 to 949. Their 95th-percentile area stayed close to 26 pixels. Singletons can include valid highlights. Hollow standard deviation remained 8.467 in every case. The shell outline and sharp grains remained recognizable. The [strongest local loss](evidence/spot.webp) was 19.09 luma codes at (294,361). Only four pixels lost ≥16 codes relative to the original. The still has a real cost in isolated pinpricks and little visible benefit.

In the [full-scene motion crop](evidence/timing.json), decoded raw glint variation fell from 0.00905 to 0.00784 linear luma. Focused variation fell from 0.310 to 0.278 display codes, just 3.47% below an equally dimmed original (0.288). These figures include legitimate motion. They measure variation without the dense reference used in the direct-light table.

## D1 and D2 · What does it cost?

| Treatment | Terrain median / p95 ms | Nonblank shader lines added / removed | Guarded edits | Main additional work |
| --- | ---: | ---: | ---: | --- |
| Original | 2196 / 2994 | 0 / 0 | 0 | Baseline |
| Off | 2327 / 2991 | 1 / 1 | 1 | Compiler can drop the direct lobe |
| Probe | 2817 / 3703 | 6 / 1 | 1 | Two derivatives, scalar variance, variable exponent |
| A | 2670 / 3789 | 7 / 1 | 1 | Derivatives, 2 × 2 solve, exponential and inverse square root |
| B | 2237 / 4561 | 10 / 2 | 2 | Four direction and material evaluations |
| C | 1836 / 2485 | 7 / 1 | 1 | Cell hash, four thresholds and distance fade |
| A1 | 1901 / 3029 | 8 / 1 | 1 | A plus original power and minimum |

[Five interleaved rounds](evidence/timing.json) on SwiftShader included completion of each terrain draw. The p95 is the largest sample. Timing variability swamps a reliable speed ranking. The results do not show that A1 or C accelerates rendering.

All candidates add zero passes, zero texture reads, zero persistent texture bytes, zero material bindings and no precomputation. They reuse the 45 MiB source maps, fixed terrain and focus cache. Added fragment arithmetic scales with shaded samples. B evaluates four subpoints regardless of distance. Hardware memory traffic, register pressure, mobile frame time and power are unknown. The measurement-only float attachment costs 78.81 MiB. Shader counts include comments. A1 uses a single guarded replacement with no new state or artistic parameters. Its covariance math is harder to rederive than the stock scalar filter. These are maintenance estimates. No fresh-agent builds were timed.

## Review and decision

**Enable A1 selectively** when subpixel crawling is visible on this original lobe and the loss in brightness is acceptable. **Disable filtering for the published still** and for shots where preserving tiny peaks matters more than this small movement benefit. Keep the direct reflection itself. **Defer** a universal setting, a separate stochastic sparkle layer and use on a new PBR lobe. A calibrated moving sand sample, a wider motion path and hardware measurements would be needed to generalize.

The [independent review and reproduction record](VERIFY.md) covers interactions, attribution, failed checks and remaining unknowns. The research is isolated. No engine, baseline or shared module change is proposed.
