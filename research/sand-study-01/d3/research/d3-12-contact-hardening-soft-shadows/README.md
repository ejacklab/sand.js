# D3-12 · Contact-hardening shadows on sand

**Keep Study 01 as shipped.** Sharp contacts and growing penumbras are achievable on this heightfield. If the goal is geometric visibility, use five disk slices for offline work. For an inexpensive static preview, a single sweep with blocker age is a useful approximation. Neither qualifies as a drop-in replacement for this sunset grade.

At a separation of four grid cells, the analytic 10–90 transition along the flat receiver spans just .133 cell. At 48 it spans 1.591 cells. The change is real, but most individual grain penumbras are too small for this mesh. Switching from the original to the disk changed focused RGB by 3.575 levels on average. Switching from a hard central ray to that same disk changed it by only .143. Most of the first difference is associated with replacing the existing broad, graded visibility response. This experiment cannot assign all of it to any one grading term.

[Original](evidence/original.png) · [Seven elevations](evidence/probe.png) · [Five disk slices](evidence/disk5.png) · [Measurement tables](evidence/RESULTS.md) · [Geometry](WALLS.md) · [Science and sources](SCIENCE.md) · [Predeclared tests](PROTOCOL.md) · [Verification and reproduction](REVIEW.md)

![Six rows of native crops with the two pilot transitions, lip, bright grains and foreground](evidence/focus-crops.png)

Read the rows from top to bottom as original, seven elevations, directional PCSS, center sweep, five slices and adaptive. Each tile is 192 × 128 native pixels. Left edges start at (380,95), (750,660), (305,325), (1350,302) and (910,955). Compare the [sharp crops](evidence/sharp-crops.png), [focused difference](evidence/focus-diff.png) and [sharp difference](evidence/sharp-diff.png). Differences are absolute RGB changes from original to five slices, multiplied by five and clipped, at x 300–1000 and y 185–465.

## What happened in the pilot?

The published baseline and browser control match exactly at 2048 × 1152. Full-strength D3-12 changes 1,062,560 pixels by a mean .56963 RGB levels across the frame. Hollow brightness stays at 33.549. Rim brightness goes from 117.019 to 116.868. The first upper pair goes from 129.241 → 113.889 to 129.593 → 116.493. Its peak absolute step falls from 15.352 to 13.099.

| Lower strip, zero-based pair | Original | Half | Full |
|---|---:|---:|---:|
| 2–3 | 15.605 | 18.185 | 20.842 |
| 4–5 | 17.734 | 17.144 | 16.619 |

The old lower maximum actually softens. Another pair takes over by half strength. More elevations redistribute light between the two endpoint responses. Bin 2 darkens by 3.79 while bin 3 brightens by 1.45. The measured change depends on where the grain pattern, lighting ramp and bin boundaries coincide. COO2's five-pixel shift makes both lower maxima land at the same pair. A strip maximum cannot establish a moving physical edge. The known-distance experiment does show widening in both legacy scans, with a broad contact floor and median width errors of 1614% and 1120% against a solar disk. Increasing seven taps to 31 costs 1027 versus 393 ms, changes focused RGB by .0215 relative to seven, and leaves the lower peak at 20.981. Additional elevations mainly converge to the same approximation.

## D3 · Geometry and appearance give different answers

The [diagonal crossing correction](REVIEW.md#correction-after-the-original-review) affected 97 five-slice vertices and 96 adaptive vertices. All fell outside the original sample. The new distant-blocker test covers this gap. The corrected renders still exceed the warmth limit.

[Raw visibility](evidence/visibility.png) uses the same row order at vertex windows (768,960), (1160,1500) and (1000,2070), each 256 × 128. White means clear. [Machine measurements](evidence/data.json), [sample rows](evidence/samples.csv) and [wall profiles](evidence/walls.json) contain the underlying tests. The [audit](evidence/audit.json) adds full-field comparisons.

| Hypothesis | Result | Evidence |
|---|---|---|
| A constant or hard mask is sufficient | FAIL | Hard gives only .00351 uniform error but resolves no wall transitions. A constant cannot pass both flat and blocked fixtures. |
| Seven elevations reproduce solar contact widths | FAIL | Nearest height width 1.035 versus .0384 cells. Flat interior is .922 instead of 1. |
| Directional PCSS at this map density resolves contacts | FAIL | 18/30 resolved. Uniform MAE .0501, 4.88% leakage and 5.32% false shadow. Deep hollow fixture MAE .118. |
| Center scan passes the median geometry screens | PASS | 30/30 resolved, 3.96% median width error, .00076 uniform MAE, .00164 edge MAE. Partial MAE .03782. A distant tail can disappear. |
| Five slices resolve these calibrated transitions | PASS | 30/30 resolved, .206% median width error, .00005 uniform and .00012 edge MAE, .00289 partial MAE. No sampled leakage or false shadow at the specified thresholds. |
| Adaptive preserves every disk tail | FAIL | It ties on the sampled Study vertices, but misses the analytic tail at distance 98. Across the grid 71 vertices differ from five slices by more than .1. |
| A physical candidate preserves the current look | FAIL | All three and adaptive exceed the warmth budget in both resolves. Probe and half pass appearance only. |
| A visible preference or mobile budget is established | BLOCKED | No blinded observers, matched photographic lighting, device measurements or motion sequence. |

The independent reference samples 4096 uniform vertices and 2048 chosen where the hard mask differs from the preceding row or column, excluding outer edges in the latter group. The CSV contains those groups in order, using row-major indices. The 151 observations with .01 < reference < .99 across both groups are deliberately diagnostic. They prevent the abundant lit and dark vertices hiding failures. The predefined .08 boundary tolerance alone was too permissive to reject a hard ray. The width gate does reject it. Increasing 512 to 2048 area rays changes visibility by .000029 uniform MAE, .000085 edge MAE and .001905 partial MAE, with worst sampled change .00586. This is convergence evidence, not a rigorous error bound. The paired disk and adaptive results cannot be separated on this sample. On the synthetic diagonal ridge the center error is .0078 versus .0002 for five slices. On the isolated cap all three candidates block the central receiver and reproduce the sampled binary contacts. This control alone would miss the PCSS failure.

**Visual review.** The darker inter-grain cuts are clearest in the lit field and the upper shadow boundary. The warm lip remains distinct and the center of the hollow barely participates in the difference image. The five-slice rim-minus-hollow contrast falls 5.5% focused. Lit field detail increases 8.3%, while red minus blue falls 6.69 levels. No obvious broad lip halo or repeating bands were visible in these crops. The raw PCSS map has speckled holes and false shadows. The photographic [grain reference](https://github.com/DigitalGrainSize/pyDGS/blob/0987382a5237218379d1878d2b54eaaaac85ca87/data/IMG_0202.JPG) shows narrow dark interstices among varied bright and dark grains. Its lighting and scale differ. The cleaned composition photograph was unavailable.

Focus reduces the sharp hard-to-disk RGB difference from .176 to .143 while spreading changes from 164,095 to 491,402 pixels. Near detail in five slices falls from 15.863 sharp to 3.030 focused. Center and disk differ by just 0.02944 focused RGB MAE, despite 9,485 vertices differing by more than .1. These are spatial differences, not temporal noise scores. No observer study establishes greater depth perception. With the geometry question resolved and the appearance failure shared across candidates, additional taps or a new light grade were outside the useful next step.

## D1 · Where time goes

The corrected run measured all ten variants on an AMD EPYC 9V74 Linux worker with Node 24.24.0 and ANGLE Vulkan SwiftShader. The [earlier benchmark](https://github.com/ejacklab/sand.js/blob/04e41795eddc36e0002cd0b493e2fd5775dc8dc9/research/sand-study-01/d3/research/d3-12-contact-hardening-soft-shadows/evidence/RESULTS.md) used a different machine and renderer. Only compare methods within a single run. [Full tables](evidence/RESULTS.md) give one instrumented CPU surface build including the scan and median synchronized draw times after one warm-up. Draws use unchanged production shaders for the cache and focus. The sharp diagnostic is separate. One-time timings vary with scheduling and compilation. The center sweep took 220 ms versus 214 ms for the original. Neither run establishes a consistent speedup.

| Scan | 256² ms | 512² ms | 1024² ms | Full scan ms | Full surface ms |
|---|---:|---:|---:|---:|---:|
| Original | 1.10 | 5.46 | 20.19 | 214 | 3260 |
| Seven | 6.05 | 13.46 | 89.52 | 393 | 3357 |
| PCSS | 41.66 | 251.04 | 726.89 | 4752 | 7857 |
| Center | 4.28 | 4.14 | 27.44 | 220 | 3386 |
| Five slices | 56.90 | 514.52 | 3398.34 | 30178 | 32960 |
| Adaptive | 44.47 | 276.04 | 1633.57 | 16133 | 19170 |

Crops use median of three after one warm-up, same spacing and different amounts of surrounding relief. They are not pure fixed-scene scaling. Legacy work is proportional to N times 2, 7 or 31 horizon updates. Center needs one per vertex. PCSS adds projected raster writes, nine searches and up to sixteen comparisons per vertex. Five slices cost up to five times N times the crossing count, with early exits. Adaptive retains the central sweep and scans 49.68% more deeply. Adaptive reduced scan time by 46.5% at a focused RGB MAE of 0.000201 relative to five slices.

Storage estimates from typed arrays exclude allocator overhead, transient objects and measurement copies. The existing height and RGBA maps each use 22.5 MiB. Legacy lines take 18 KiB for two, 63 KiB for seven. Each candidate uses a 22.5 MiB float result. Center adds about 27 KiB of lines. PCSS adds 4863 × 2767 floats, about 51.3 MiB. Disk keeps a crossing list per active slice. Adaptive adds a 5.625 MiB mask and center lines. The research recorder adds another 22.5 MiB of raw values. No peak resident memory or hardware bandwidth counters were measured. All candidates reuse mineral alpha. No extra GPU texture, vertex fetch or recurring draw is required. The shader still fetches five heights and one mineral texel per vertex. Refocus uses the existing cache. Regenerate direct visibility when terrain or sun changes.

## D2 · Build cost

The measured replacement regions span 11 lines original, 17 probe, 23 center, 55 PCSS, 53 disk, 71 adaptive including comments and blank lines. No engine, shader, external runtime dependency or public API changes. The offline validation harness has separate requirements. Center adds one blocker age, one angle pair and the segment function. A fresh implementer must handle ties and steep drops. Disk adds path traversal, clipping and slice weights. Adaptive also needs a selection mask. PCSS adds projection scale, bias, search extent and filter sampling. The center scan appears easiest to maintain for this fixed light. That is a source-based judgment, with no measured agent build-time trial.

**Integration decision.** Leave the original enabled by default. Use center when geometric contact is the goal and the changed grade is acceptable. Use five slices for static images and check thin or distant blockers against the independent ray reference. Defer adaptive until tail coverage matters less than bake time or a conservative bound exists. Avoid this PCSS configuration. Reassess on another seed and a calibrated photograph before proposing production changes.
