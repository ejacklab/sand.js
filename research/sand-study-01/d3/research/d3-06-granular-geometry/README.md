# D3-06 · Which grains survive the surface?

**Test better spacing first when crowded grains are the problem.** At the same placement count, choosing among four nearby sites reduced close neighbors by about a third in all three seeds. An additional 27,627–28,394 grains each occupied one connected patch of at least two grid vertices. The added cost is a 22.5 MiB scratch grid and a slower placement step. Where positions must stay fixed, selective cuts on larger grains add variety at the cost of more fragmented patches.

Keep Study 01 unchanged. Its heightfield is useful for the intermediate and distant views. At close range, the grid blends neighboring grains together. Local refinement separates them but makes their repeated round shapes more obvious. The evidence does not support switching automatically between the tested resolutions.

[Decision rules](PROTOCOL.md) · [Photographs and sources](SOURCES.md) · [Algorithms and measurements](METHOD.md) · [Run it](VERIFY.md) · [Independent review](REVIEW.md)

![Native crops at 1100, 5400 and 10800 world units, with unchanged sand, fixed cuts, varied cuts, sorting and spacing](evidence/first.webp)

Read down each column. In the first column compare the large pale crowns at lower left. In the middle column, look for the patch of fine bright sand under size sorting. The plate uses the published seed, native 508 × 228 crops starting at (770,462) and the same center focus within each column. The full [original frame](../../../Sand-Study-01.png) has the original higher focus.

## Split · Which problem does each edit address?

The original generator makes **1,032,192 attempts**, then adds ten shell chips. At each grid vertex only the tallest sample survives. The bright and dark mineral values follow the winner. A million attempts therefore do not imply a million visible grains. The [existing probe](../../modules/d3_06_grain_geometry.py) changes the crown shape but repeats one set of cuts on every grain and shell.

We inspected [Pescadero beach photographs and published measurements](SOURCES.md) before choosing what to keep. Worn and angular grains coexist within a sieve class. Slivers appear between larger grains. Black gaps obscure some contacts. The [texture comparison](REFERENCE.md) found much stronger directional contrast in the original close render than in four photographs. Low camera pitch and grazing light confound that difference. We have no matched photograph, physical scale or observed placement history for Study 01.

The first three [experiments](variants.py) each start from the original. Only the first changes geometry. The other two change placement while preserving the full ordered stock of grain sizes, axes, orientations, colors and jitter states.

| Trial | Physical question | Method and risk |
| --- | --- | --- |
| Shape | Can worn and broken crowns catch light differently? | Rotate and vary three cutting planes per grain. Cutting every crown can reduce shadow relief. |
| Sort | Can coarse and fine grains form distinct patches? | Exchange integer locations between pairs according to size and smooth noise. The field can print an artificial pattern onto the bed. |
| Space | Can we avoid excessive crowding while allowing projected overlaps? | Score the original and three local alternatives against previous centers. Placement order matters and the penalty ignores radius. |

## Run · What changed on the bed?

The original seed has a median equivalent footprint diameter of **2.48 cells**. The 10th and 90th percentiles are 1.94 and 5.92. Median short/long axis ratio is 0.689. Median height parameter divided by equivalent radius in world units is 0.612. Major-axis concentration is 0.00086 on a 0–1 scale. The marks have little preferred direction even though the projected image does. None of these quantities measures true 3D sphericity or roundness.

| Published seed | Exposed | Only one vertex | Close neighbors | Size correlation | Relief SD | Zero sun byte |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 450,649 | 128,663 | 70.13% | .004 | .901 | 13.82% |
| Fixed probe | 428,723 | 121,946 | 70.13% | .004 | .820 | 11.96% |
| Shape | 428,167 | 122,299 | 70.13% | .004 | .818 | 11.93% |
| Sort | 461,747 | 141,267 | 69.71% | .081 | .908 | 13.26% |
| Space | 500,740 | 151,134 | 46.57% | .005 | .895 | 13.67% |
| Mixed | 452,777 | 131,001 | 70.13% | .004 | .845 | 12.57% |
| Partial | 453,891 | 132,550 | 69.93% | .030 | .904 | 13.62% |
| Indexed | 454,355 | 133,024 | 69.97% | .031 | .903 | 13.65% |
| Combined | 501,715 | 152,877 | 46.57% | .005 | .840 | 12.45% |

Exposed means owning at least one vertex after all competition. A close neighbor lies less than half the sum of equivalent radii away. These are projected proxies. They do not measure solid contact, porosity or actual visible grains. See [surface records for all seeds](evidence/surfaces.json) for quantiles, lags, ownership and input checks.

### What the follow-ups resolved

- **Keep a mixture of shapes.** The [normalized crown test](evidence/profiles.json) found one profile in the original, one in the fixed probe and 512 in 512 varied samples. Shape still looked soft and lost about 5% of exposed grains. Mixed leaves the smaller grains alone and cuts roughly two thirds of qualifying larger ones. It produced 87 profiles and retained 98.8% of normalized sampled cap volume. Its slight exposure gain disappears if single-vertex winners are excluded.
- **Weaken sorting only where the scene calls for it.** Sort increased local correlation but raised the near center by 5.77 levels on the first seed, exceeding our five-level flag. Partial weakened the field by swapping fewer pairs. Independent review found that it selected pairs by the second grain's orientation. [Every one of 148,748 exchanges](evidence/selection.json) had a second angle below 108°. Retain this failure. Indexed instead selects by pair number. It reduced that share to 59.94% and increased neighbor size correlation by .026–.029 across seeds. Coarse patches remain an artistic choice.
- **Spacing did more for exposed detail than combining effects.** Space reduced the fraction of close neighbors from 70.1–70.3% to 46.6–46.8%. The effect persists beyond singletons. Its lag-three center count excess was about 6% on the first seed, a small spacing signature. No reviewer saw obvious rows. The Combined trial applies Mixed at the same Space centers. It had 721–826 fewer multi-vertex winners than Space alone across seeds, plus more implementation work.
- **The relief change spans several scales.** At horizontal separations of 1, 4 and 16 cells the original RMS height differences were .509, 1.083 and 1.265. Shape yielded .482, .975 and 1.146. Space stayed closer at .505, 1.072 and 1.256. Lower crowns reduce both height variation and the number of fully dark sites in the graded sun map.

### Do the winning vertices actually touch?

Independent review raised a concern about counting disconnected fragments as one patch. In the published seed, 321,986 original grains won at least two vertices. Of these, 28,180 had vertices split across separate patches. We followed [mesh edges between vertices of the same owner](METHOD.md) and excluded any owner with more than one patch.

| Single connected patch of at least two vertices | Seed 83704216 | Seed 191713 | Seed 426007 |
| --- | ---: | ---: | ---: |
| Original | 293,806 | 294,348 | 294,522 |
| Space | 322,200 | 321,975 | 322,909 |
| Mixed | 288,281 | 288,848 | 289,057 |
| Combined | 316,109 | 316,063 | 317,027 |

Space increased the count by 9.4–9.7% across seeds. Mixed reduced it by 1.9%, a larger penalty than the totals including fragments suggest. This strengthens the case for spacing alone. [All 27 ownership checks](evidence/connectivity.json) measure the top surface before camera occlusion. They cannot show where two solid grains would touch.

![Matched views of spacing, corrected sorting, selective faceting, rejected angle-coupled sorting and their follow-up](evidence/later.webp)

## D3 · What changed on screen?

The [browser controls](evidence/browser.json) reproduced the original PNG byte-for-byte. The probe changed 2,240,863 pixels, increasing mean rim luma from 117.02 to 120.42. All rankings below use the same native GLES path. Its initial original and probe differ from their browser counterparts by 0.198 and 0.187 RGB codes on average. No cross-renderer pixel equivalence is assumed.

| Trial | Close / intermediate / distant RGB MAE | Center luma shift across 12 captures | Horizontal detail retained |
| --- | ---: | ---: | ---: |
| Fixed probe | 6.49 / 3.37 / 2.99 | +1.89 to +3.64 | 94–96% |
| Shape | 6.95 / 3.66 / 3.11 | +1.84 to +3.87 | 94–96% |
| Sort | 28.59 / 14.68 / 11.09 | +0.57 to +5.77 | 96–103% |
| Space | 16.68 / 9.41 / 6.22 | −0.96 to +0.41 | 100–101% |
| Mixed | 4.55 / 2.58 / 2.23 | +1.13 to +2.44 | 96–98% |
| Partial | 17.72 / 10.19 / 8.04 | +0.05 to +1.93 | 97–103% |
| Indexed | 17.43 / 10.01 / 7.96 | −0.03 to +2.81 | 96–103% |
| Combined | 18.13 / 10.05 / 6.66 | +1.18 to +2.52 | 96–98% |

RGB mean absolute errors are against the matching original on seed 83704216 in the central 720 × 360 pixels. Moving a grain moves its highlights and shadows. Large error measures change, without identifying a more realistic image. The last two columns span all three seeds, three distances and the original focus view. No final center pixel clipped. [108 frame records](evidence/frames.json) · [Lip, shell and foreground controls](evidence/controls.webp)

### What should change with distance?

At the origin, a median 2.48-cell equivalent diameter spans about 17.0, 3.4 and 1.7 horizontal display pixels at the three distances before foreshortening and focus. A typical far grain therefore contributes to texture even when there are too few pixels to see its corners.

At the distant scale keep the heightfield. Its isolated p95 silhouette error is 0.26 px in the [256-grain diagnostic](LOD.md). At intermediate scale that rises to 0.52 px. Inspect glints before increasing resolution. Near the camera it reaches 2.56 px. Seven exposed caps in the isolated test fell entirely between samples. Only 8× refinement per axis brought the close error below half a pixel. Over the entire bed this would require 2,880 MiB for two source textures alone.

The [seven near-view captures](LOCAL.md) test a smaller patch at fixed vertex count. Re-evaluating caps at 2× and 4× separates crowns but raises horizontal contrast by 31% and 53%. Selective faceting at 2× still gives a 33% jump relative to native Mixed. Hold automatic switching until footprint filtering and transitions are tested. Where a shot exposes gaps underneath grains, consider closed local geometry. Even infinite heightfield resolution fills a visible undercut. The [sphere test](LOD.md#a-shape-a-heightfield-cannot-retain) demonstrates that limitation.

### Where the other modules matter

![Single-effect pairs on original and Mixed. The lower row shows a jagged ridge when depth-aware focus is enabled.](evidence/effects.webp)

Compare columns 1 and 2, then 3 and 4. Each pair isolates one existing effect on the original seed and focus. The final row reveals a hard, jagged edge in both depth-aware views. At (135,70), the red channel rises from 145 to 210 on the original and falls from 137 to 32 on Mixed. That 170-code response difference survives despite a frame-wide average of only 0.025. The effect depends on the depth boundary, so a small image average cannot rule out a regression.

| Existing treatment | Effect MAE on original / Mixed | Mean response difference | Pixels differing by >8 |
| --- | ---: | ---: | ---: |
| D3-02 Beckmann 0.15 | .323 / .259 | .128 | 1,255 |
| D3-07 granular scattering | 3.116 / 2.865 | .627 | 23,089 |
| D3-09 diagonal occlusion | .544 / .525 | .356 | 0 |
| D3-05 depth-aware focus | .082 / .080 | .025 | 782 |

Each signed response subtracts the same geometry with the effect off. Compare the two responses by mean absolute channel difference and count pixels exceeding eight codes in any channel. The three shipped probes use full strength. The PBR trial uses the [previous study's research option](../d3-02-pbr/README.md). None of their implementations changed. [Interaction records](evidence/interactions.json) · [Independent checks](REVIEW.md#interactions-at-fixed-centers)

## D1 and D2 · Cost and implementation

Five fresh Node processes per method measured the original count. The lower and higher counts use one process each at the same grid size. Time in milliseconds. The three stamp columns correspond to 516,096, 1,032,192 and 1,548,288 attempts. Generation includes the entire surface and its baked lighting. RSS is the median process peak in MiB. Terrain and lens are separate synchronized software draws at the original camera, three samples after warm-up. At these sample counts nearest-rank p95 is the maximum. Added lines compare generated JavaScript with the original.

| Method | Stamp ½ / 1 / 1½ | Generation median / p95 | RSS | Terrain median / p95 | Lens median | Added lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 1538 / 1795 / 2510 | 4343 / 4650 | 111.5 | 1727 / 1848 | 417 | 0 |
| Probe | 1230 / 2196 / 2555 | 4847 / 5144 | 110.2 | 1793 / 1837 | 530 | 6 |
| Shape | 1213 / 2201 / 3270 | 4959 / 5665 | 111.0 | 1544 / 1906 | 342 | 13 |
| Sort | 1185 / 2087 / 2654 | 4728 / 6441 | 110.8 | 1526 / 3289 | 388 | 33 |
| Space | 2079 / 2956 / 4114 | 5609 / 6162 | 133.0 | 2080 / 2154 | 547 | 30 |
| Mixed | 1772 / 1943 / 3509 | 4151 / 4779 | 111.3 | 1106 / 1310 | 253 | 17 |
| Partial | 915 / 2166 / 3205 | 4498 / 4929 | 111.0 | 1104 / 1814 | 340 | 33 |
| Indexed | 1211 / 1950 / 3631 | 4376 / 4960 | 111.0 | 1809 / 2367 | 485 | 34 |
| Combined | 3020 / 3560 / 5356 | 6153 / 7840 | 133.1 | 1611 / 1635 | 482 | 47 |

Space added 1.27 seconds to median cold generation in this environment. Its grid is temporary. All nine approaches still render 11,796,480 terrain triangles from the same 45 MiB of source textures. Doubling placement attempts adds stamp work without increasing triangle count. Sort has little extra storage but duplicates the RNG-sensitive ellipse walk. Mixed avoids that coupling and the extra grid. Shared CPU load varied during the draw tests. The differences between terrain times do not demonstrate that any method accelerates rendering. [Raw timings and digests](evidence/timing.json) · [Memory and maintenance](TIMING.md)

## Decision

Use Space as a research option for visibly crowded placements, Mixed for shape variation on a fixed layout, and Indexed only with evidence of spatial sorting. Leave the combined change and automatic level transitions out of the default. The next decisive comparison would match a real, unsieved bed's scale, light and camera, including views where overhangs are visible. This study measures a static upper surface. It leaves physical packing, motion, mobile GPU cost and photographic superiority open.
