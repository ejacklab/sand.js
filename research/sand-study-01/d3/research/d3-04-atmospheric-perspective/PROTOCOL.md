# D3-04 · Plan before the first render

**Question.** Can the air separate sand ridges by distance while preserving the grain texture and color of the near field? The decision can differ by scene. A small change from clear is desirable in a close photograph. In a landscape a visible distance cue is the point.

## Split

The optics researcher checks the literature. The lead freezes the inputs, implements the three alternatives, chooses follow-ups and runs SRR. An independent image reviewer will inspect matched crops, challenge one regression and recompute a measurement. A separate technical check will challenge the transport and the evidence. Only D3-04 is selected. All edits stay in this research directory. No change to the engine, the study or any shared module.

* Freeze [dev 5ec9535](https://github.com/ejacklab/sand.js/tree/5ec95354beaaf555a6479d30abb848071c5f56a4). Use the original seed 83704216, 5400-unit camera, pitch .40, original low sun, 2304 × 2560 surface, 3031 × 1704 target, focus .352 and 2048 × 1152 output. Verify the published RGB pixel for pixel with the D3-02 replay. Assume 5400 units per metre for the close-up hypothesis. The scene has no measured scale.
* Build a separate controlled dry dune landscape in metres, seed 83704216, 16:9, fixed low sun, camera and geometry. Validate clear visibility of near, middle and far terrain before any treatment. Retain a single input for all final landscape comparisons. Freeze the camera, surface and display transform inside each comparison.
* Controls are clear and the exact shipped prototype at .5 and 1 in Study 01. Include the unchanged formula as a diagnostic in metre coordinates on the dunes. Its 4200-unit onset has no physical calibration.
* Compare A, a uniform medium with a stated optical range, B, exponential height density with a closed-form path integral, and C, separate molecular and dust extinction with directional in-scattering. Apply each independently before tone mapping. Use the same 15 km, 5% optical range at the datum. Use a dense numerical calculation as a model reference. This is synthetic validation, with no measured sky, visibility or target photograph.

## D3 first

1. Require nonnegative finite output, continuous response through horizontal sightlines, unit transmission at zero path and zero density, and decreasing transmission with distance along a common ray. For a constant gray medium check the 5% distance and the analytic contrast of equal-distance light and dark patches. Check both sun-facing and opposite rays. Do not extrapolate display-space differences into perceived metres.
2. On the close-up keep at least 98% of original rim-minus-hollow display luma contrast and 98% of mean absolute horizontal and vertical neighbor variation in the sharp near bank (x 270–650, y 390–460). Measure a soft foreground control (x 640–1040, y 860–1020) and the distant shell area (x 1650–1950, y 120–260). Preserve the hollow standard deviation within 5%. Use the existing rim and hollow rectangles, Rec.709 weights on 8-bit display RGB and top-left, half-open bounds. Prefer off if mean channel change is below one code without a visible gain.
3. For the dunes use fixed distance masks (near <200 m, middle 200–1500 m, far ≥2500 m). Exclude sky, take adjacent differences only inside the same mask. Keep ≥95% of clear near detail. Seek ≥20% reduction of far display detail while retaining ≥25%. Check near/far contrast order on identical linear patch pairs. Retain silhouettes and compare the brightness jump across depth edges. Require <0.1 percentage point added clipped pixels in either scene.
4. Report channel error against a converged two-species single-scatter calculation on fixed rays, per-channel transmission, and the direction of airlight. Check a smooth distance ramp for abrupt steps, flat runs after quantization, and contours on actual frames. Attribute model mismatch separately from sampling error. Ask the visual reviewer about depth ordering, color cast, foreground and artifacts. No calibrated color or human depth claim.
5. Run interaction pairs only after isolation. Hold the stock 52-tap lens fixed and compare before/after focus. Use unchanged Modules 01 and 05 as fixed diagnostic controls if helpful. Compare the same D3-04 increment with and without the other term. Keep these pairs out of the ranking.

## D1 and D2

Measure synchronized terrain or shading passes in isolation, one warm-up followed by ≥5 interleaved samples. Retain raw milliseconds, median and nearest-rank p95. Count new GPU targets, reads and estimated resource bytes. Separate one-time preparation and exclude reference and diagnostic buffers from the implementation budget. Software timings cannot predict GPU frame rates. Count changed shader sites, added nonblank lines, bindings and required settings. Test rebuilds and missing or ambiguous anchors. Do not infer new-agent success from these proxies.

## Decision rule

If the numerical error or visible banding of a promising candidate can be explained by integration, change only its integration and compare again. If distance contrast washes out, test a more transparent atmosphere as a separate weather condition. If the physical treatments are imperceptible at close range, use the visible prototype as an interaction stress control. Retain failed trials. Prefer the simpler model where the measured or visible gain is negligible. Stop when a further preference would need a real sample or a different scene.
