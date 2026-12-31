# D3-02 · How should dry grains catch the low sun?

**Keep the original scene unchanged. Carry Beckmann at slope width 0.15 forward as a research option.** The original direct highlight can return more energy than it receives in a white-light test. Beckmann removes that defect and keeps distinct flecks. It also lights up a dark grain that the original suppressed. Without a matched photograph or measured material, the evidence supports the angular model but cannot settle which picture looks more like this sand.

[Original frame](../../../Sand-Study-01.png) · [Compare all ten captures offline](REPRODUCE.md) · [Optics and primary sources](OPTICS.md) · [Decision rules](PROTOCOL.md) · [Measurements](evidence/frames.json)

![Study 01, narrower GGX and three Beckmann widths. The first three columns show native crops and the last enlarges the same grain five times.](evidence/widths.png)

Look at the bright point near the center of the last column. Then look at the same grain in the second column at native size. That difference is small in context, even though the measured change is large. The shell and the boundary of the hollow are useful controls.

## What changed

The [original shader](../../../study.js#L213-L227) multiplies a narrow cosine power by a random mineral brightness raised to 1.3. The [shipped experiment](../../modules/d3_02_pbr.py#L10-L26) blends in a GGX dielectric response and uses that brightness to choose roughness. The [grain generator](../../../study.js#L99-L112) gives us no evidence that dark grains have rougher surfaces.

We ran the original, the shipped probe at 0.5 and 1.0, and a diagnostic with only the direct glint disabled. We then changed the direct glint alone on fresh copies of the same source. All three alternatives use quartz-like Fresnel reflection and account for facets hiding one another. We varied the assumed distribution of facet slopes. The mix was the most complex and performed worst on the two initial image preferences.

| Model | Why test it | What could go wrong |
| --- | --- | --- |
| GGX | Its long tails allow reflection away from perfect alignment. It is a direct comparison to the shipped model. | Faint broad shine can make dry grains look coated. |
| Beckmann | A Gaussian slope distribution confines reflection to more closely aligned facets. | Real grains can have more steep facets. Narrow widths can create isolated bright spots. |
| Two GGX widths | A weighted surface mixture can represent smooth and rough patches without another texture. | Widths and coverage are guesses. The broad component can spread light and weaken the central accents. |

The [implementation](models.py) changes neither geometry nor the renderer. We left the artistic diffuse color, sparkle, bright mineral term, shadows, sun, exposure and focus pass untouched. The study's [local light adjustments](../../../study.js#L148-L153) can produce a sun multiplier above one. This experiment cannot establish energy conservation for the complete material.

## D3 · What the frames show

The [fixed protocol](PROTOCOL.md) compares 345,000 pixels across the sharp lip and lit field. Subtract the no-glint frame from each result in 8-bit display brightness Y. **Spread** counts pixels gaining at least 2 codes. **Points** counts those gaining at least 16. These are pixel counts, not counts of grains. We preferred at least 753 points and at most the original spread. We also inspected actual crops. A smaller difference from the original has no inherent realism advantage.

| Treatment | Spread | Points | Peak ΔY | Raw ceiling | RGB MAE | Decision |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Original | 7,982 | 1,506 | 79.48 | 44,083 | 0 | Reference |
| Glint off | 0 | 0 | 0 | 36,775 | 0.540 | Diagnostic |
| Probe 50% | 8,253 | 1,041 | 68.50 | 41,342 | 0.205 | Excess spread and partial legacy response |
| Probe 100% | 7,964 | 403 | 50.82 | 38,268 | 0.437 | Too few points |
| GGX 0.13019 | 9,203 | 764 | 86.61 | 38,948 | 0.422 | Narrow it |
| Beckmann 0.13019 | 6,481 | 1,011 | 95.11 | 39,094 | 0.324 | Keep for lower spread |
| Dual GGX | 11,782 | 495 | 78.75 | 38,829 | 0.511 | Reject this mixture |
| GGX 0.10 | 7,126 | 797 | 101.41 | 39,150 | 0.385 | Less spread, higher peak |
| Beckmann 0.11 | 5,128 | 984 | 103.91 | 39,267 | 0.339 | Narrowing cost points and raised the peak |
| **Beckmann 0.15** | **7,902** | **1,049** | **85.54** | **38,972** | **0.323** | **Best balance for further comparison** |

Raw ceiling counts terrain texels with any RGB channel at 255 before focus and tone mapping, out of 5,164,824. A ceiling hit flags possible saturation, without measuring how far the input exceeded range. RGB MAE averages absolute channel differences from the original over the final 2048 × 1152 image. All final frames had zero clipped pixels.

* **The dominant shine survives without this term.** Glint off leaves 36,775 of 44,083 raw ceiling hits. Bright lips, shell accents and most grain color remain. The other artistic terms set a limit on how different Module 02 can look.
* **Broader Beckmann reduced extreme points.** Widening from 0.13019 to 0.15 reduced pixels gaining at least 64 codes from 11 to 5 while increasing the 16-code count from 1,011 to 1,049. Narrowing to 0.11 raised the extreme count to 20.
* **The spread result is sensitive.** At a one-code cutoff Beckmann 0.15 reaches 12,316 pixels against 11,701 originally. At three codes it reaches 6,080 against 6,424. Prefer 0.13019 if faint reflection across the image matters more than isolated peaks. See the [post-hoc threshold sweep](evidence/thresholds.json).
* **Controls stayed close.** All hollow means round to 33.549. Rim means range from 116.873 to 117.229 versus 117.019. Lit-field detail ranges from 12.540 to 12.712 across variants versus 12.713 originally. The shell kept its shape and the foreground remained soft. No reviewer saw an unambiguous continuous plastic film.

### Why the new bright spot appeared

At (1557, 384) final Y goes from 97.22 with glint off to 106.73 originally and 182.76 at Beckmann 0.15. A [diagnostic render](spot.py) found an almost mirror-aligned facet at the nearest terrain texel (2305, 568). Its normal dotted with the half-vector is about 0.99937. Mineral tone is only 0.027 and the local sun multiplier is about 1.22. This combination almost turns off the old highlight. Quartz reflection still responds to the angle. The [measured direct term](evidence/spot.json) rises from 0.063 to 1.192 before tint, blur and tone mapping. The five-by-five neighborhood confirms that the rise is local. These are quantized inputs, not an inversion of the 52-sample lens pass.

### Controls and first round

![Original, glint off, and both strengths of the existing Module 02.](evidence/controls.png)

![Original versus the three alternatives at equal peak normal density.](evidence/models.png)

The [crop script](plates.py) takes unscaled 290 × 160 rectangles at (210,291), (1390,289) and (1190,510). Only the last column uses 5× nearest-neighbor enlargement of a 41 × 32 patch starting at (1537,368). No exposure adjustment.

## D1 · Computational usage

Ten warm terrain draws per treatment, one unmeasured warm-up each, rotating starting position each round. Times include draw setup, clearing and waiting for completion on software SwiftShader. They exclude surface generation, shader compilation, focus, readback and PNG encoding. Nearest-rank p95 with ten observations is the maximum. The [raw samples](evidence/timing.json) overlap substantially.

| Treatment | Median ms | p95 ms | Median of paired differences, ms | Faster rounds / 10 |
| --- | ---: | ---: | ---: | ---: |
| Original | 2,244 | 3,016 | 0 | — |
| Glint off | 2,221 | 2,694 | −17 | 5 |
| Probe 50% | 2,095 | 2,911 | −173 | 6 |
| Probe 100% | 2,125 | 3,183 | −185 | 6 |
| GGX 0.13019 | 1,859 | 3,487 | −73 | 5 |
| Beckmann 0.13019 | 1,880 | 2,536 | −59 | 7 |
| Dual GGX | 1,978 | 3,876 | −10 | 5 |
| GGX 0.10 | 2,056 | 3,075 | +144 | 2 |
| Beckmann 0.11 | 2,162 | 3,603 | +130 | 4 |
| Beckmann 0.15 | 2,148 | 3,236 | +230 | 2 |

Each difference subtracts the original in the same round. Beckmann 0.15 illustrates why the lower standalone median is insufficient evidence of a speedup. Its paired median was slower and it won only two rounds. All variants use the same terrain draw (360 instances, 11,796,480 triangles), two source textures, one intermediate target and one two-triangle focus draw. Added scene buffers, passes, texture bytes and texture reads are zero. Shader temporaries, driver memory, power and hardware GPU time were unmeasured.

## D2 · Build simplicity for AI agents

| Treatment | Nonblank shader lines added / removed | Guarded replacements | Parameters to explain |
| --- | ---: | ---: | --- |
| Original | 0 / 0 | 0 | Existing power, gain and mineral weighting |
| Glint off | 1 / 2 | 1 | None |
| Probe 50% or 100% | 12 / 1 | 1 | Blend, two roughness endpoints and F0 |
| Each single GGX | 22 / 2 | 2 | Width and index of refraction |
| Each Beckmann | 26 / 2 | 2 | Width and index of refraction |
| Dual GGX | 23 / 2 | 2 | Two widths, coverage and index |

All ten scripts passed syntax checks and rendered. All 24 missing or duplicate anchor mutations for the six new variants were rejected. The two-width mix adds little text yet evaluates two responses and needs more material assumptions. For a new width, one entry in [the model table](models.py#L8-L18) reuses the same helper and guarded edit. These are maintenance proxies. We did not time fresh agents, count their tokens or estimate first-attempt success from one implementation.

## Review and next decision

The lead selected the experiments and wrote the shaders. A separate optics researcher checked published models. COO1 independently inspected the frames, challenged the preferred width and recomputed image measurements. A separate technical reviewer verified the records, caught a counting error and checked the math independently. [Reproduction and review notes](REPRODUCE.md) include the corrections and unsuccessful trials.

**Hold adoption.** The angular defect is measurable and the three new approaches remove it under the tested conditions. The visual choice remains open. The decisive next evidence would be a matched dry-sand sample under the same low sun and view, with measured highlight width and mineral variation. Repeated tuning on this one constructed frame could reward the scoring thresholds. No module, baseline or engine update is proposed here.
