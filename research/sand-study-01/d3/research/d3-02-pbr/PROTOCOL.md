# D3-02 • Decision rules before capture

The published frame shows bright grains, a warm ridge, a dark readable hollow and soft foreground. Is it possible to give the direct highlight a defensible dry dielectric angular response without spreading a shiny film or losing those grain cues? No calibrated photo or measured slopes for this patch are available. A spatial change alone cannot establish realism.

## Split

Use the pinned Study 01 at dev 417d63fb5a3ba944570e16b5edd9158598de777d. Check the JS and page hashes with the D3 loader. Keep seed 83704216, camera, 2048 × 1152 output, 3031 × 1704 terrain, focus 0.352, sun, grain field, material channels, sparkle, diffuse, shadows, tone curve and blur. Only replace the direct glint calculation. Run serially, one source copy per condition. Defer every other module.

1. Reproduce the original. Compare decoded RGB with the published PNG. Investigate any mismatch. Hold on a structural discrepancy, mean absolute channel difference above 1 code, or wrong dimensions, draws or triangle count. Use the local render for all differences.
2. Include the shipped D3-02 at its default 0.5 and full 1.0. Also suppress only glint as a diagnostic to measure how much of the visible shine this term controls.
3. Compare single GGX, single Beckmann and a two-width GGX mixture with the same dielectric Fresnel and nominal peak normal density. A second width must earn its cost. Ask for independent review of actual frames and at least one control outside the target.
4. If a physically plausible model loses bright flecks or spreads light too broadly, vary its slope width alone. If it clips or creates spikes, try broader slopes. Keep rejected trials. Stop when another change would need an unmeasured assumption or cannot be distinguished. No automatic adoption.

## D3 first

* Check the isolated white-light specular term for finite nonnegative output, zero on the back side of either hemisphere, symmetric BRDF (divide by projected light first), dielectric normal and grazing limits, and integrated directional reflectance at most 1 within 0.005 quadrature tolerance. Test several directions including grazing. This is a rejection test, not proof of total energy conservation.
* Measure 8-bit display Y = 0.2126 R + 0.7152 G + 0.0722 B. Half-open rectangles use top-left coordinates. Retain rim [515,770) × [245,285) minus hollow [515,770) × [350,400) mean contrast within 5%, hollow mean within 1 code, and sunlit field [1300,1600) × [250,400) mean absolute adjacent difference (average of x and y) within 5%. No increase in final clipped pixels. Count raw target saturation separately because tone mapping can conceal it.
* Evaluate the sharp lip and field [200,1700) × [230,460). Subtract the no-glint frame after identical display processing. Report positive Y increments of at least 2 (spread) and 16 (pronounced points), p99.9 increment, and raw red/green/blue ceiling hits. Seek discrete points with less broad sheen and fewer saturation losses. Prefer retaining at least half the original pronounced-point count and no increase in spread. Check actual crops at equal zoom for continuous shine, dead grains, hard pinpricks and spill into the hollow. Check the foreground and shell beyond the target. These are study-specific safeguards and preferences, not psychophysical thresholds.
* Judge the angular model and image separately. If visual evidence is tied or uncalibrated, say so. Never interpret error against the starting image as error against nature.

## D1 and D2

Use one warm-up then at least five interleaved, synchronized terrain draws per variant on the same software backend. Record raw milliseconds, median and nearest-rank p95, draw/triangle/texture changes and extra allocations. Treat tails as descriptive. Do not infer device FPS. If timings overlap, avoid speed rankings.

For build simplicity measure changed shader lines, adjustable scalar inputs, new resources and guarded edit sites, plus whether applying the edit to the frozen source builds and renders. Check that absent or duplicate anchors fail. Use these as maintenance proxies only. Prefer the simpler model on a visual tie. These measures cannot establish fresh-agent effort or success rate.
