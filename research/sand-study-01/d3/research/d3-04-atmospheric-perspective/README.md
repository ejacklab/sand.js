# D3-04 · When does distance change the look of sand?

**Keep atmospheric perspective off for Study 01. For the long dune view, use one midpoint of directional dust and molecular scattering (C1) at the scene's stated optical range.** At a 15 km optical range it retained **98.83% of nearby detail** and **49.78% of distant detail**. The sunward ridges become lighter and the foreground ripples stay distinct. On steep paths through a deep layer, use two steps (C2) as the next comparison.

[Compare 16 full-size dune renders offline](compare.html) · [Original close-up](../../../Sand-Study-01.png) · [Plan and thresholds](PROTOCOL.md) · [Algorithms and original sources](METHOD.md) · [Verification and reproduction](VERIFY.md)

![One-step atmospheric perspective on the dunes. Bright foreground ripples lead toward overlapping, paler distant ridges.](evidence/one.webp)

Open [clear air](evidence/clear.webp) and [one step](evidence/one.webp) at the same zoom. In a local checkout, open `compare.html` beside its `evidence` folder. Drag the divider over the left skyline and the shadow just above the foreground. The viewer reads lossless captures and needs no WebGL or network access.

## Split · What had to improve

A close photograph needs dark gaps, sharp grains and a legible shadow under the bank. A landscape needs separation between receding ridges. The working hypothesis was that applying the same distance constants to both scales could flatten the hollow and leave the desert too clear.

The [original study](../../../README.md) has no measured world scale. We kept the original shader, seed 83704216, camera, sun, 52-tap focus and 2048 × 1152 output for the control. The replay matched **all 2,359,296 RGB pixels** of the published image. For the physical tests we assumed 5,400 units per metre, giving a roughly 31 cm field across the center. The [separate landscape](scene.cjs) contains terrain between 48.24 m and 8.52 km in the rendered view. Its seed, camera, light, geometry, sky and 1536 × 864 output stayed fixed. Never compare detail scores between the two scenes.

Before rendering, we set [different acceptance limits](PROTOCOL.md) for each scene. Three independent approaches tested a calibrated uniform medium (A), a height-dependent layer (B) and two-species directional scattering (C). The original probe at half and full strength was the legacy control. The refinements followed the first image and ray reviews.

## Run · D3 first

### A close-up needs very little air

The [radial distance readback](evidence/scale.json) explains the failure. Every visible terrain sample is beyond the [prototype's onset](../../modules/d3_04_atmosphere.py#L9-L14) at 4,200 units. The range is 4,490–6,924 units, or 0.83–1.28 m under the scale assumption. Median transmission at half strength is 94.60%. For uniform 15 km air it is 99.98%. At half strength the hollow rises from 33.55 to 50.40 display luma while the rim rises only from 117.02 to 119.42. The shadow loses definition.

| Study 01 | Rim minus hollow | Hollow standard deviation | Sharp bank detail | Soft foreground detail | Shell detail | Mean RGB change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Clear | 83.47 | 8.47 | 6.602 | 2.598 | 8.513 | 0 |
| Probe 50% | 69.02 | 4.89 | 5.679 | 2.495 | 7.522 | 3.482 |
| Probe 100% | 60.14 | 3.61 | 5.142 | 2.401 | 6.720 | 6.245 |
| A · Uniform | 83.38 | 8.44 | 6.593 | 2.597 | 8.509 | 0.0254 |
| B · Height | 83.38 | 8.44 | 6.593 | 2.597 | 8.509 | 0.0254 |
| C2 · Directional | 83.38 | 8.44 | 6.593 | 2.597 | 8.509 | 0.0262 |

[Measurements and input hashes](evidence/models.json) use 8-bit display codes. Detail is average local luma variation. The physical versions all kept more than 99.8% of bank detail and contrast, with hollow variation within 0.4% of clear. The probe failed the 98% contrast and bank limits and the 5% hollow tolerance at both strengths. The close-up reviewers saw no useful gain from the physical versions. The atmospheric code can be omitted for this photograph.

![Six matched Study 01 crops. A visible gray veil fills the hollow in both prototype rows. The three calibrated rows are almost identical to clear.](evidence/close.webp)

### Long views need a distance cue

The same probe now starts at 4.2 km. At full strength it changed only 7,713 of 1,327,104 pixels. The original preset misses most of the visible range. A passes the detail bounds but gives the distant bed a uniform gray cast. B restores warmer shadows. C2 gives a brighter veil toward the low sun and a cooler far field across the light.

| Dunes at 15 km | Near retained | Middle retained | Far retained | Ridge jump | Skyline jump | Far color error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Clear | 100% | 100% | 100% | 26.30 | 48.09 | 30.949 |
| Probe 50% | 100% | 100% | 98.57% | 26.08 | 47.90 | 30.716 |
| Probe 100% | 100% | 100% | 97.37% | 25.90 | 47.73 | 30.529 |
| A · Uniform | 97.91% | 74.58% | 33.84% | 15.24 | 28.39 | 8.834 |
| B · Height | 98.94% | 83.51% | 58.14% | 18.95 | 36.83 | 8.401 |
| C2 · Two steps | 98.83% | 82.05% | 49.72% | 17.70 | 32.14 | 0.015 |
| B1 · Height and directional source | 98.93% | 82.64% | 51.46% | 17.98 | 33.34 | 2.352 |
| C4 · Four steps | 98.83% | 82.03% | 49.70% | 17.69 | 32.12 | 0.004 |
| **C1 · One step** | **98.83%** | **82.11%** | **49.78%** | **17.72** | **32.22** | **0.051** |

The [distance mask](evidence/ranges.png) selects 517,400 near pixels below 200 m, 392,718 at 200–1,500 m and 59,823 at or beyond 2,500 m. The intervening 87,668 stay in whole-image comparisons. The [clear detail values](evidence/models.json) are 3.965, 1.521 and 3.772 codes. Our targets were at least 95% near and 25–80% far. Jumps measure luma differences across 4,166 depth edges and 1,536 skyline crossings. Far error is absolute RGB error against the [numerical atmosphere](evidence/diagnostics.json) on 923 sampled far pixels. It estimates agreement with a chosen physical model. There is no calibrated desert photograph.

![Native crops of clear, full probe, uniform, height, directional height, two-step and four-step treatments. The left ridges brighten toward the sun.](evidence/landscape.webp)

**Transitions and artifacts.** All 269,495 sky pixels remained identical in each frame. No candidate added clipped pixels. The thin broken highlights along crests already appear in clear air. The reviewers saw no new halo or obvious contour bands. In the [smooth dark-patch test](evidence/rays.json) at 15 km on the center horizontal ray, every physical treatment stepped by at most one display code per 5 m sample, yet identical quantized values persisted for 53–74 samples. Smooth low-texture expanses still carry banding risk. The fixed sky can disagree with heavy haze.

### Which refinements were worth keeping?

1. **Change only the light source in B.** [B1](evidence/refine.json) took the [far color error](evidence/diagnostics.json) from 8.40 to 2.35 codes. It preserved the warm sand that the independent image reviewer preferred. Its gray extinction underestimates distant blue by 5.66 codes at 15 km.
2. **Increase C from two steps to four.** [C4](evidence/diagnostics.json) cut the [worst linear ray error](evidence/rays.json) from 0.00219 to 0.00055. Only 13,060 pixels (0.984%) changed, by at most one code, with a mean channel difference of 0.0033. The reviewer could not distinguish them. Leave four steps out of this view.
3. **Challenge the choice under different visibility.** The [weather test](WEATHER.md) held the sky and light fixed while varying the dust column. At 50 km A retained 65.91% of far detail and its far error fell to 3.34 codes. B1 was warmer but missed blue by 10.53 codes. A single gray extinction is a weak approximation when the molecular fraction grows. At 5 km both directional finalists retained less than 25% of far detail across the full mask. The reviewer saw sunward ridges merge. This is a presentation failure for the requested view. A real dust event could warrant that obscuration.
4. **Try removing the loop.** Under the [one-step rule](SIMPLIFY.md), C1 stayed within one channel code of the reference at all 16,530 sampled terrain points in each of the three conditions. On the full frames it differed from C2 by at most one code. It kept the same pass or fail outcomes. The [inclined ray test](evidence/single-rays.json) exposed a limit. At a 260 m rise over 10 km the worst C1 linear error reached 0.00852. Prefer C2 for stronger height changes and recheck the actual view.

| Optical range at datum | B1 near / far | C1 near / far | C2 near / far | C1 sampled far RGB error |
| --- | ---: | ---: | ---: | ---: |
| 5 km | 96.86% / 22.30% | 96.78% / 21.90% | 96.77% / 21.80% | 0.061 |
| 15 km | 98.93% / 51.46% | 98.83% / 49.78% | 98.83% / 49.72% | 0.051 |
| 50 km | 99.66% / 78.47% | 99.56% / 74.77% | 99.56% / 74.72% | 0.022 |

[Weather plate](evidence/weather.webp) · [Weather measurements](evidence/weather.json) · [Weather color errors](evidence/weather-colors.json) · [C1 measurements](evidence/simplify.json) · [C1 color errors and frame differences](evidence/single-colors.json)

### Scattering, volumetric light and focus

A 3 km horizontal line through the eye altitude transmits 0.549 in A and 0.755 in B. [C2 transmits](evidence/rays.json) 0.754 red, 0.740 green and 0.706 blue. At that range a dark patch has red radiance 0.470 toward the sun's azimuth and 0.132 looking away. In B the value stays at 0.164 in both directions. This directional difference is a useful lighting cue even with the same camera and terrain.

Atmospheric perspective integrates light along the viewing path. [Volumetric lighting](../../modules/d3_01_volumetric.py) samples a local dust layer and sunlight visibility within it. Stacking both treatments can count the same particles twice. [Depth of field](../../modules/d3_05_dof.py) changes how neighboring samples mix after the terrain pass. Its blur can hide or spread a contrast change. The [interaction crops](evidence/interaction.webp) use the visible half-strength prototype as a stress test because the calibrated close-up change is tiny.

| Unchanged companion setting | Rim contrast before → after | Sharp detail retained |
| --- | ---: | ---: |
| Original focus | 83.47 → 69.02 | 86.03% |
| Module 01 at 0.25 | 80.26 → 67.22 | 87.77% |
| Module 05 at 0.50 | 83.34 → 68.91 | 86.05% |

[Each pair](evidence/interactions.json) differs only by the Module 04 increment. Before the focus taps the [tone-mapped estimate](evidence/diagnostics.json) already falls from about 77.7 to 64.1, with byte-identical focus depth. Neither companion rescued the probe. These controls have no influence on the ranking. We made no changes to their implementations.

## D1 · Computational usage

Warm synchronized draw times below give median / nearest-rank p95 in milliseconds on CPU software rendering. The [six close-up rounds](evidence/timing-study.json) and [eight dune rounds](evidence/timing-dunes.json) include the geometry pass. The [seven follow-up rounds](evidence/timing-reduced.json) compare C1 and C2 in the same session. A dash means the variant was outside that run.

| Treatment | Study 01 | Dunes | Dunes follow-up | Isolated shading, first / second median |
| --- | ---: | ---: | ---: | ---: |
| Clear | 5200 / 6534 | 616 / 808 | 1346 / 1512 | 6.80 / 3.32 |
| Probe 50% | 5159 / 5905 | 665 / 832 | — | 9.63 / 4.05 |
| Probe 100% | 5273 / 6699 | 606 / 724 | — | — |
| A | 5118 / 6052 | 591 / 668 | 1360 / 1670 | 8.53 / 4.17 |
| B | 4747 / 5410 | 620 / 768 | 1280 / 1601 | 10.57 / 4.88 |
| B1 | — | 616 / 796 | 1406 / 1571 | 11.07 / 4.93 |
| C1 | — | — | 1421 / 1786 | 10.70 / 5.65 |
| C2 | 5863 / 6076 | 668 / 793 | 1347 / 1614 | 14.79 / 7.78 |
| C4 | — | 621 / 761 | 1457 / 1771 | 18.50 / 9.44 |

**Whole-draw speed remains unresolved.** The clear baseline moved substantially between runs. C1 beat C2 in only 3 of 7 paired terrain rounds. We then [replayed frozen surface RGB and distance](cost.py) instead of submitting 6,144,002 triangles. In [one 24-round run](evidence/timing-fragments.json) and [a repeat](evidence/timing-repeat.json) C1 took less time in 19 and 24 pairs, respectively. Median paired savings were 4.45 and 2.11 ms. These isolates include a shared input read and direction reconstruction. They support a relative shading cost on this host. Device frame rate and battery impact remain unknown.

Every candidate adds **zero terrain passes, texture fetches, render targets and persistent texture bytes**. The existing study still caches its focus target. The dune fixture uploads 135,243,324 bytes of vertex and index data. The diagnostic float image alone costs 20.25 MiB at 1536 × 864 and is absent from exported variants. Registers, generated program size and actual device allocation were not measured.

## D2 · Build simplicity for AI agents

The [builder](build.py) makes an offline page from the pinned study. Every treatment needs one guarded fragment insertion and no new runtime bindings. Nonblank lines count the inserted code. These are implementation proxies. No timed agent-build trial was run.

| Treatment | Shader lines | Decisions beyond the existing camera and light |
| --- | ---: | --- |
| Probe | 3 | Strength, onset and constant source |
| A | 3 | Metres per unit, optical range and fixed airlight |
| B | 6 | A plus local altitude, layer height and horizontal limit |
| B1 | 12 | B plus angular phase and dust fraction |
| C1 | 12 | Two density profiles, three wavelength proxies, source and scattering parameters |
| C2 / C4 | 15 | C1 plus cell count and integration order |

## Review and recommendation

The optics research, implementation and independent reviews were separate. COO1 preferred B1's warmer distant color. The technical review reproduced the case for C1 on the fixed landscape. **For a renderer that must carry the same model across visibility settings, prefer C1 here.** B1 remains a defensible artistic option for this light. The extra steps are useful if height variation challenges the midpoint. Leave the effect disabled for short clear paths with no useful visible gain, or when distance units are unknown. A visible near-camera dust plume needs a separate lighting and density decision.

The [review record](VERIFY.md) covers failed trials and the limits of the evidence. For a photographic claim, the next comparison needs a real scene with known distances, visibility, sun direction and exposure. No engine, shared module or original study was changed.
