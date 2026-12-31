# D3-11 · Can the hollow show more grain and still look deep?

**Yes, in this view.** Try the valley adjustment at 0.75 for this low-sun shot when the wall is hard to read. It uses a smooth sky distribution to favor grains facing the brighter part of the sky. Limiting the adjustment to occluded sand preserved the warm field and blurred foreground. Keep the original as the general default. The difference from a simpler matched fill is small, and the mask depends on how this particular scene grades occlusion.

[Original 2048 × 1152](../../../Sand-Study-01.png) · [Pilot](evidence/pilot.webp) · [Valley](evidence/valley.webp) · [Same mask without direction](evidence/valleyMatch.webp) · [Amplified change](evidence/valley-delta.webp)

![Native crops showing the hollow, rim, sunlit grains and blurred foreground in each trial](evidence/crops.webp)

Open the strip at 100%. Compare the first two rows with the last two. The middle wall in the pilot is cooler and easier to see, but the small troughs between bright grains lose contrast. In valley, the darker floor remains continuous under a more legible wall. The lit lip and shell still stand out. Differences between the last two rows are easiest to see on individual facets. There is no clear visual preference at thumbnail size.

## D3 · How much is just brightness?

| Frame | Hollow mean | Interior detail | Field detail change | Rim minus hollow | Foreground detail change |
|---|---:|---:|---:|---:|---:|
| Original | 33.549 | 2.1693 | — | 83.47 | — |
| Pilot 0.55 | 39.787 | 2.4650 | −5.95% | 80.35 | −5.24% |
| Valley without direction | 37.226 | 2.4033 | −0.04% | 80.22 | −0.08% |
| Valley 0.75 | 37.197 | 2.4856 | −0.07% | 80.48 | −0.16% |

Valley increased average neighboring luma differences inside by **14.58%**. A direction-free render achieved **10.79%**. After matching hollow means the angular advantage was **3.51%**. Against a separate display gain control it was **3.34%**. Most of the improvement comes from adding light. The small remainder clears both thresholds in the [predefined protocol](PROTOCOL.md). These values quantify image texture, not recovered physical detail.

Rim-to-hollow separation retained 96.42%. The five top-to-bottom hollow strips fell from 39.49 to 35.04, compared with 35.97 to 31.51 originally. Lip detail rose 0.23%. Blue minus red in the hollow moved +0.42 code and field warmth fell 0.004 code. All original highlights above the screen threshold survived. All lighting variants had 44,083 pre-focus ceiling pixels and zero display ceiling pixels. Existing clipping remains.

### Why did almost everything change?

The [pilot](../../modules/d3_11_skylight.py) responds to the product of graded sun visibility and the grain's cosine term. Even with visibility one, a grazing grain with zero cosine gets 82.28% of the shadow weight. Cool light is added on top of the existing sky. The exponent 0.80 attenuates less in cavities than the original 1.32.

The [raw mask crop](evidence/mask.webp) encodes pilot weight, clamped graded visibility and AO in red, green and blue. Across the raw frame, 80.18% had positive quantized weight and 26.65% had both positive weight and visibility at least half. RGB changed on 77.45% of the 3031 × 1704 target. The [52-sample lens](../../../study.js#L255-L269) combines nearby samples before the shoulder, gamma and dither. After that stage 97.46% of display pixels changed, including small rounding differences. Only 58.71% changed by at least three luma codes. Valley reduced those two display fractions to 25.35% and 9.15%. The [pilot difference](evidence/pilot-delta.webp) and [valley difference](evidence/valley-delta.webp) show 128 plus eight times signed RGB change, clipped then box-reduced.

### Decisions from the seven waves

1. **Pilot FAIL.** Independent reproduction matched the [published observations](../../PILOT.md). The field and color costs exceeded the limits.
2. **Gradient, low-order spherical harmonics (SH) and horizon FAIL.** A shadow-map gate protected sun-facing areas. The gradient lost 2.09% blurred detail. SH stayed within preservation limits but fell 0.95% below simple gain. The horizon version lifted the hollow to 45.91 and weakened its depth. The constant control performed similarly to the gradient.
3. **Redistribution FAIL.** Strong angular replacement beat gain by 7.01% but reduced mean hollow brightness. Its constant counterpart confirmed headroom for a lift.
4. **Lower horizon FAIL.** At 0.18, brightness recovered to 38.19 but detail trailed gain by 6.75%. A synthetic ridge exposed a leakage path. Stop this family.
5. **Balanced FAIL.** Restoring the constant SH component beat matched fill by 3.63%. Field and foreground losses reached 2.58% and 3.34%.
6. **Soft FAIL.** At 0.50 the foreground still lost 2.41% and the matched advantage fell to 1.83%.
7. **Valley PASS for this frame.** Within the sun gate, the 90th percentile of hollow AO was 92/255 and the 10th percentile in the blurred area was 166/255. Fade the stronger adjustment out across AO 0.45–0.70. This data-dependent choice passed all screens. A fresh scene would be more informative than further tuning here.

[Complete results](evidence/RESULTS.md) · [Measurement data](evidence/metrics.json) · [Equations, sources and trade-offs](METHOD.md) · [Reproduction, independent reviews and limitations](VERIFY.md)
