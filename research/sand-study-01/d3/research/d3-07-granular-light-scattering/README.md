# D3-07 · Can a neighboring grain light a shadow?

**Keep scattering disabled for the published Study 01 view.** The four-sample prototype brightens grain edges through solid ridges. A visibility-tested diffuse bounce solves the tested leaks and comes closer to a physical reference. That improvement matters on an isolated shadowed grain. At the original camera it changes very few pixels enough to see, at substantial setup cost.

[Decision rules](PROTOCOL.md) · [Optics and photographs](SOURCES.md) · [Algorithms](METHOD.md) · [Diffuse reference](REFERENCE.md) · [Independent review](REVIEW.md) · [Reproduce](VERIFY.md)

![Only the shadowed receiver. The existing probe stays bright behind a blocker. Dense preserves the illuminated edge and goes dark behind the blocker.](evidence/reference.webp)

Read across the first row for a lit grain beside a shadowed one. The second row matches average receiver brightness to the reference. The last inserts a ridge, which also changes nearby surface normals. The [matched axial test](REVIEW.md#axial-wall) isolates the visibility check. Black indicates zero received light within the grain outline. This [small independent radiosity render](REFERENCE.md) exposes differences that the full image hides.

## Split · Three possible paths

The [original](../../../study.js) has sky, graded sunlight, occlusion and several highlight terms. Disabled means no additional D3-07 term. The [shipped prototype](../../modules/d3_07_granular_scattering.py) compares the mean sunlight weight three cells away in four axial directions with the local weight. It adds 16% of any positive excess times the receiver base, sun and AO. It never checks the source color, facing slopes or intervening terrain. The stored weight includes artistic grading. Dividing by .38 can yield more than one.

We chose three [independent alternatives](transport.js). Each redistributes a bounded part of direct diffuse light. We kept clear air from Module 01, separated direct highlights as in [Module 02](../d3-02-pbr/) and left the dry bed and lens intact. Module 03 treats open water separately. [04](https://github.com/ejacklab/sand.js/commit/be9f9711392e1a7929a7fd9f06c956c4f451af57) concerns the path through air, [05](https://github.com/ejacklab/sand.js/commit/8d87783082ea6b2284557be3c06ae3653c60a0e3) the camera, and [06](https://github.com/ejacklab/sand.js/commit/4a8f0f0ded6fea0f35dbe3e9bf0fc1119b35ac70) showed how often grains survive as tiny disconnected patches. We tracked each winning stamp in a separate array.

| Candidate | What it tests | What can go wrong |
| --- | --- | --- |
| Inside | Same-grain transfer to eight adjacent sites with channel-dependent absorption | A visible fragment gives no true thickness. One-site grains have nowhere to send light |
| Bounce | One diffuse exchange among facing patches of different grains or bed, testing interior lattice sites | Twelve offsets miss directions and subcell blockers |
| Walk | Three successive exchanges on that same graph | Repeats graph errors and consumes more memory. Each reflection loses energy |

## Run · Visibility mattered more than more bounces

The first diffuse reflection supplied 99.4% of converged receiver luminance in the two-cap test. Bounce recovered only 34.5%. Walk recovered 33.3%. Both cleared the axial wall but missed a [diagonal blocker](METHOD.md#controlled-tests), leaking .03462 and .03398 red respectively. We retained both and tried **Dense**, one bounce with 36 offsets and a check at each crossed triangle edge. It returned zero through both tested blockers.

| Linear RGB on the receiver | Raw mean absolute error | After matching mean luminance | Blocked luminance |
| --- | ---: | ---: | ---: |
| Disabled | .010627 | .010627 | 0 |
| Four taps | .007556 | .005532 | .014488 |
| Inside | .010627 | .010627 | 0 |
| Bounce | .006960 | .003306 | 0 |
| Walk | .007090 | .003229 | 0 |
| Dense | **.003973** | **.002957** | 0 |

Dense reduced error by 43% versus Bounce. Matching brightness still left an 11% advantage. It reached 62.6% of target luminance. Finite reach, projected area and the treatment of grazing contact all limit the result. We changed support and visibility together. The test cannot assign that gain to one change alone. Inside staying black across labels is expected. This reference measures external diffuse exchange.

## D3 · Is there a visible benefit in Study 01?

![Three native distance crops per method and signed close differences](evidence/views.webp)

In the first column the probe fills large dark flanks. Inside softens individual bright crowns. The diffuse variants are hard to distinguish without the difference column. Gray encodes no change there. The other colors show signed channel shifts multiplied by eight, with display clipping. Compare down each column at the same zoom.

| Full strength | Center RGB change near / middle / far | Near mean luma shift | Near detail retained | Original focus pixels changing over 8 |
| --- | ---: | ---: | ---: | ---: |
| Off | 0 / 0 / 0 | 0 | 100% | 0 |
| Probe | 5.130 / 3.127 / 2.967 | +5.169 | 93.3% | 450,712 |
| Inside | 1.062 / .469 / .391 | +.010 | 96.9% | 921 |
| Bounce | .155 / .069 / .057 | +.040 | 99.5% | 10 |
| Walk | .153 / .068 / .060 | +.038 | 99.6% | 9 |
| Dense | .416 / .174 / .134 | +.063 | 98.7% | 336 |

RGB change is mean absolute distance from disabled in display codes. The last column counts full-frame pixels with any channel changing by more than eight. Half strength reduced Dense's near RGB change to .210 and the probe's luma shift to +2.817. Only the full probe crossed the five-level guard. Removing the average shift from Dense leaves .455 levels of absolute near luma difference. Its small effect has structure. No center clipped in the final images. Before the lens, saturation anywhere in RGB at original focus fell from 44,169 terrain pixels to 42,774 with Dense. [Frame measurements](evidence/frames.json)

![Original focus on the rim and hollow at both strengths](evidence/strength.webp)

At original focus the native rim moves from 116.99 to 122.19 for the probe and 116.98 for Dense. Every treatment leaves the deep hollow rectangle unchanged. With no lit neighbors in range, increasing strength cannot light this hollow. The [browser controls](evidence/browser.json) reproduced the published PNG byte for byte. Native off and probe differ from their corresponding browser captures by .198 and .185 RGB codes on average. All rankings use paired native frames.

## Inside a grain

![Top views of one masked dome under reversed lighting and changing size or shape](evidence/cap.webp)

The [backlight test](evidence/cap.json) rotates the light and mask across a cap of radius five and height three. Transfer reaches just one column into the shadow. Reversal mirrors the result. Flattening the dry grain to height one raises the red fraction from 1.36% to 1.56%. Halving both dimensions raises it to 3.46%. A fixed one-cell range covers more of a small grain.

| Sensitivity case | Inside red / green / blue delivered to shadow | Dense red at adjacent grain |
| --- | ---: | ---: |
| Dry | 1.36 / 1.13 / .88% | .03906 |
| Wet | 1.91 / 1.63 / 1.30% | .02757 |
| Quartz-rich | 2.85 / 2.81 / 2.74% | .04319 |
| Dark | .23 / .18 / .14% | .01378 |

Each percentage divides by the matching input channel. The last column uses the separate open valley with positive-x illumination. These are controlled [parameter choices](METHOD.md#controlled-material-proxies). They show how increasing entry and reducing diffuse escape can coexist for wet sand. The [published optical measurements](SOURCES.md) constrain plausible mechanisms. They do not supply RGB coefficients for this bed. Real quartz, films and dark inclusions require scale, mineral maps and closed grains. There is no matched photograph establishing a color or realism ranking.

## Interaction checks

The [ten additional captures](evidence/pairs.json) turn on one existing technique at a time. Measure Dense minus off with the technique enabled, then subtract the same response with it absent. At the original view the largest absolute channel differences were 3 for Beckmann .15, 11 for faceted geometry, 2 for filtered glints, 2 for diagonal occlusion and 3 for directional sky. Geometry alone produced three pixels above eight. Small display differences can coexist with overlap in the underlying lighting.

Fund exchange only from direct diffuse. Keep PBR and glint energy outside this estimate. Rebuild after geometry or baked AO changes. Apply AO once at emission. Sky remains separate and can already brighten the same shadow. Never stack the four-tap term with these models. The vertex budget passed all 139 controlled cases, but interpolation, the original artistic direct term and nonlinear mapping prevent a scene-wide conservation claim.

## D1 and D2 · What does it cost?

| Method | Bake ms at ½ / 1 / 1½ counts | Full-count generation ms before bake | Node peak MiB | Warm terrain draws ms |
| --- | ---: | ---: | ---: | ---: |
| Off | — | — | — | 1124 / 900 |
| Four taps | — | — | — | 961 / 920 |
| Inside | 653 / 1156 / 1087 | 2284 | 296.6 | 1112 / 1204 |
| Bounce | 1431 / 1479 / 1612 | 2508 | 296.6 | 1273 / 1205 |
| Walk | 4090 / 5677 / 4223 | 2143 | 400.8 | 1005 / 1086 |
| Dense | 3912 / 4855 / 5335 | 2359 | 296.6 | 1231 / 1386 |

[Scaling records](evidence/scale.json) use one fresh Node process per cell at fixed 2304 × 2560 resolution. Counts are 516,096, 1,032,192 and 1,548,288 plus ten chips. The two controls have no extra bake or ownership grid. For unchanged generation [Module 06](https://github.com/ejacklab/sand.js/blob/4a8f0f0ded6fea0f35dbe3e9bf0fc1119b35ac70/research/sand-study-01/d3/research/d3-06-granular-geometry/TIMING.md) has a separate benchmark. Do not subtract across runs. Transport scales with grid size and eligible paths. More stamps can alter occupancy without adding triangles. The irregular timings reflect shared CPU conditions. Two post-warmup samples on software GLES cannot establish a speed ranking or mobile frame rate.

Four taps is the simplest live edit. The experiments add a 22.5 MiB owner grid, 67.5 MiB of normals, a 90 MiB RGBA32F map and one extra vertex sampler. Walk adds 135 MiB for two RGB buffers. Dense adds an offset table and triangle edge logic. All retain the two existing draw passes. The research harness regenerates the bed separately to obtain labels. A production bake could collect them in the original generator. A camera or strength change can reuse the result.

## Decision

- **Published, distant or frequently relit scenes** — keep D3-07 off. The probe is cheap but fails the blocker test.
- **Static close compositions with neighboring lit and shadowed grains** — test Dense when local accuracy warrants the bake. Inspect a paired crop before keeping it. Sparse Bounce is suitable for an exploratory preview where diagonal misses are tolerable.
- **Resolved pale grains under backlight** — try Inside alone for a restricted edge effect. Disable it for opaque grains, unresolved crowns and physically important undercuts. Do not infer transmission depth from a label.
- **Enclosed bright cavities** — reserve multiple exchange for a separate reference showing higher orders matter. The current Walk spends more and preserves the sparse visibility error.

The heightfield supports short visible surface paths. It lacks hidden interfaces, true thickness and refracted exits. A stronger claim about transmission needs a matched closed-grain path trace and a calibrated photograph of the same material and lighting.
