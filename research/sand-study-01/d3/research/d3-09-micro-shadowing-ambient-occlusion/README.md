# D3-09 · How much sky can a sand grain see?

**For a static close-up, try eight directional horizons evaluated on the actual grid, applied to sky light only.** Keep the two directional sun tests. For this scene the optional `graded` version also deepens the existing broad hollow shading. Leave the published study unchanged. Its darker well and stronger sunlit texture remain valid artistic choices.

The grid method reduced mean visibility error from **0.11962 to 0.00426** on 4,096 interior vertices against independent triangle rays. The original diagonal probe gave 0.11983. These are errors on a 0–1 scale for a horizontal receiver under uniform sky. They measure geometric obstruction. They cannot establish which photograph looks most natural.

[Compare four previews offline](compare.html) · [View the original](../../../Sand-Study-01.png) · [Decision rules and revisions](PROTOCOL.md) · [Physics, sources and implementation](METHOD.md) · [All measurements](RESULTS.md) · [Reproduce and review](VERIFY.md)

![Original and three independent methods compared with the revised eight and sixteen direction horizons, before blur, at initial focus and matched in brightness](evidence/first.webp)

Read across the bank at native size. In the right column a single exposure adjustment matches each frame's mean displayed luma to the original. A adds dark outlines around contacts. B and C reveal more texture on the inside wall but lift the darkness of the hollow. Magnifying the unlit test maps makes the cause easier to see.

## Split · What should cast a shadow?

One low sun already has two horizon scans. Its visibility drives diffuse sunlight and three highlight terms. The blue mineral channel carries a different estimate of valley darkness, multiplied by a broad height grade. This channel attenuates both ambient and direct diffuse light. A ridge can therefore darken the direct path even when it faces away from the sun. The graded option leaves the original sun visibility responsible for the direct path.

The first three independent estimates were **A**, eight-way multi-scale slopes, **B**, the largest horizon slope per azimuth integrated over elevation, and **C**, 24 binary sky rays at sparse distances. A tests the simplest extension. B avoids counting a rising wall repeatedly. C tests whether a few explicit directions suffice. All use the same static heightfield, including terrain hidden from the camera. No screen-space pass or new texture is needed. The [source analysis](METHOD.md) traces the original darkness and explains why the research excludes a second specular masking term.

## Run · Which gaps are real?

![Uniform-sky visibility of a slit, wall, ridge and hollow. The last row is an independent 2048-ray integral.](evidence/targets.webp)

Look at the thin wall. Parallel dark stripes appear where the original radii happen to hit it. The apparent light between stripes is a sampling error. B also misses the wall between radii 3 and 6. With the denser traversal, the wall crest stays bright while visibility falls toward its base. These are raw visibility maps. A white crest is expected with no higher obstruction.

| Estimate | Interior error ↓ | Worst rotation range ↓ | Slit center error ↓ | Thin wall center error ↓ | Full-grid estimate time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | .11962 | .10730 | .08306 | .20802 | 0.55 s |
| Diagonal probe | .11983 | .05855 | .07664 | .17002 | 1.03 s |
| A · slopes | .18538 | .03500 | .28464 | .17904 | 2.60 s |
| B · horizon | .01191 | .02364 | .08637 | .19578 | 3.14 s |
| C · rays | .02452 | .05296 | .05478 | .17265 | 5.29 s |
| Grid 8 | .00426 | .02234 | .02160 | .01548 | 4.99 s |
| Fan 16 | .00174 | .00722 | .00242 | .00654 | 24.01 s |

Times are three-run warmed medians for the isolated JavaScript calculation on this machine. Errors use separate rays through the triangles. Rotation measures the range of mean signed residuals across 12 orientations, taking the worst scene. A constant matched to the reference mean gets perfect rotation consistency but .392 slit error. The per-vertex check prevents that false win.

**Why refine B?** B gave the best of the three real-surface scores but overestimated mean sky at the wall center, .940 versus .744. The first correction evaluates triangle crossings between nominal radii. Eight directions then gave .734. Specializing the traversal to axis and diagonal grid steps gave the same packed map and both identical frames. We call that implementation Grid 8. A six-cell limit made the hollow center .810 versus .497. Keep 24 cells for this grid. Moving the reference cutoff from 24 to 96 changed the real samples by .0020 on average.

**When does sixteen help?** Fan 16 is the closest tested estimate. Against 8,192 rays on a smaller set the errors were .00108 and .00387 respectively. The initial 1,024-ray reference differed from its half-count comparison by .00258 over the full interior set. The last digits deserve caution. The two final ungraded frames differ by just 0.071 displayed RGB levels on average after blur and 0.123 before. Use 16 for examining sharp synthetic barriers or an offline sensitivity check. Eight is the better cost compromise here.

[All fixture errors](evidence/sky.json) · [Orientation values](evidence/rotations.json) · [Profiles through the maps](evidence/targets.json)

## Where the original darkness comes from

![Ablations of the sun tests, valley term, altitude multiplier, sky coupling and direct lighting](evidence/controls.webp)

The original well averages 27.68 luma units. Removing the two directional tests lifts it to 52.41. Disabling the valley estimate alone gives 56.39. Removing the broad multiplier alone gives 35.97. Bypassing sky AO gives 77.11. Removing only direct AO leaves the well at 27.68 while lifting the frame mean from 96.61 to 100.72. Thus sky attenuation dominates this particular dark patch. The effects overlap and the display curve is nonlinear. These differences cannot be added as shares of total darkness.

Keeping only the lower or higher sun elevation gives mean frame luma 92.34 or 99.99. Both leave this well unchanged. Removing only height gain on the direct path changes the frame by 3.04 RGB levels on average. Removing all authored direct gain changes it by 5.13. The original and probe omit the local estimate in the border belt. Their belt error is .087, versus .0041 for Grid 8 with outward rays open.

## A better visibility estimate can flatten the picture

![Half strength, altered range, separate sky shading and the broad grade compared at fixed geometry](evidence/choice.webp)

Matched contrast is the difference between a bright rim and the well relative to the original difference. Detail measures neighboring luma differences within the well.

| Treatment | Matched contrast after blur | Matched contrast before blur | Matched well detail after blur |
| --- | ---: | ---: | ---: |
| Grid 8 in original lighting | 84.39% | 83.72% | 121.9% |
| Grid 8 on sky only | 84.99% | 84.41% | 119.8% |
| Grid 8 on sky with deeper grade | **92.21%** | **91.96%** | **102.9%** |
| Same deeper grade alone | 83.26% | 82.56% | 108.9% |

The first two missed the 85% threshold. For the last pair we changed the existing broad coefficient from .47 to .65 as an **artistic follow-up**. Neither the reference nor a measured material specifies this coefficient. With the same grade, local visibility restores much of the lost contrast. No tested image gained pixels at or below five luma units. We saw no obvious bright outline around the graded rim. The matched well still rises from 27.68 to 35.03, and a separate sunlit patch loses about 5% of its texture variation. These are reasons to offer a choice.

![Native central terrain at three eye distances with all starting methods and two revisions](evidence/views.webp)

At the three camera distances the graded version's local variation divided by mean luma was .115, .141 and .177. The original gave .119, .146 and .183. The slight softening persists before lens filtering. The [original-camera measurements](evidence/frames.json) separately retain 93.0%, 99.5% and 95.4% of matched post-blur variation in the near, middle and far patches. Mineral tone and warmth bytes are unchanged in all 23 surfaces. At the previously studied bright grain the matched patch peak changes from 175.3 to 170.1. This is a brightness observation, with no motion or material validation.

![Packed blue maps, signed differences and original-focus near and far grains](evidence/distance.webp)

## D1 · Cost and reuse

A 2304 × 2560 surface has 5,898,240 vertices. Each existing texture occupies 22.5 MiB. All candidates retain the float heights and RGBA8 minerals. The two existing sunlight scan arrays total 18 KiB. Grid 8 needs scalar loop state and short direction literals, no additional grid. There are **zero new GPU passes, samplers or uploaded bytes**. Saving an independent 8-bit visibility map for later editing would cost 5.625 MiB. These are storage calculations. Driver padding, heap peaks and hardware bandwidth were not measured.

For one interior vertex the original uses 24 neighboring heights and the probe 48. A and B read 48. C reads at most 432, with early exit per ray. The generic eight-way implementation evaluates 194 crossings with two source reads each. Grid 8 uses 160 full vertex reads plus 34 two-height midpoint tests, 228 source reads. Fan 16 evaluates 614 crossings. At four bytes per read the Grid 8 interior upper bound over a full grid is 5.38 GB of logical reads. Caching, repeated indices and clipping change actual memory traffic. These counts exclude the common center and sunlight work.

The [corrected timing sweep](evidence/timings.json) gives Grid 8 medians of 304, 1,257 and 4,989 ms when doubling both grid dimensions each time. Generic eight-way took 8,030 ms at full size. The [initial stride experiment](evidence/prefix.json) is excluded from scaling conclusions. A separate single cold surface build took 1.47 s for the original, 7.05 s for Grid 8 and 5.21 s for graded. The last two call the same kernel and illustrate noise. Warmed software draws for original and graded were 631 and 809 ms for terrain and 63 and 97 ms for refocus. Even identical focus code showed substantial variation. These non-interleaved runs cannot isolate a GPU speed change. Refocusing reuses the cached radiance. Recompute visibility when height changes. With fixed spacing a local height edit can affect receivers within the support radius. The directional sun can propagate farther.

## D2 · Build simplicity

The original has 292 nonblank study lines excluding whole-line comments. The probe has 296. The shared test implementation of A, B and C gives 330 each, including inactive branches. Fan 16 has 320. The specialized Grid 8 and graded pages have 303. Grid 8 inserts one local function and replaces one accumulation block. Graded additionally changes one fragment expression and one broad coefficient. All previews use the bundled engine, existing focus events, no additional runtime packages and no new public API. Reference compilation and measurements are research-only tasks. Source counts are a proxy for what an agent has to review. No fresh-agent build time was measured.

## Review · Enable, disable or defer

- **Enable** the graded sky-only option on static, dry terrain when contact placement matters and the brighter shadow is welcome. Use the raw Grid 8 calculation as a geometry diagnostic.
- **Leave the change disabled** for the published image, quick rebuilds, frequently disturbed sand, or a client that needs the exact original shadow and sunlit detail. Keep both existing sun tests.
- **Defer** automatic adoption, a directional sky model and moving-sand performance claims. The single-layer geometry, uncalibrated sky, absent matched photograph, and software-only timing limit the evidence. The recommendation applies to this cell spacing and triangle orientation.

The [independent review and agent record](VERIFY.md) covers counterexamples and verification. This branch contains experiments only.
