# Pilot · How dark should the hollow be?

**Lead decision · Keep Study 01 unchanged.** Directional sky fill is the stronger candidate for seeing texture in the shadow. The chosen strength also costs detail in a sunlit area. The soft-shadow experiment preserves the dark floor but alters different edges in opposite directions. Both deserve comparison with the reference before adopting a change.

[Original Study 01 frame](../Sand-Study-01.png) · [Region measurements and frame hashes](verification/regions.json)

## What the agent chose

| Wave | AI decision | SRR result |
| --- | --- | --- |
| 1 | [11 only, strength 0.55](plans/fill.json). Inspect a cool shadow under warm light. Skip a wet pool, dust and distance haze | Captured the baseline and one candidate |
| 2 | [12 only, strength 1.0](plans/edge.json). Since fill changed the rim too, change sun sampling alone | Reused the baseline and captured one candidate |
| 3 | [Zero modules](plans/stop.json). Hold both candidates for comparison | Stopped without checks or rendering |

A separate cache replay reused both jobs and the same review request. The other ten modules stayed unloaded during the two full-size experiments. The [reproduction steps](README.md#capture-real-frames) generate the full frames locally.

## Findings

All pixel coordinates start at the top left and use half-open bounds. Brightness here is a weighted sum of 8-bit display RGB, with weights 0.2126, 0.7152 and 0.0722. These are display values, without linearization.

| Observation | Original | 11 | 12 |
| --- | ---: | ---: | ---: |
| Mean in hollow, x 515–770, y 350–400 | 33.549 | 39.787 | 33.549 |
| Mean on rim, x 515–770, y 245–285 | 117.019 | 120.139 | 116.868 |
| Changed RGB pixels out of 2,359,296 | 0 | 2,299,341 | 1,062,560 |
| Mean absolute RGB difference, 0–255 | 0 | 4.49464 | 0.56963 |
| Interior local contrast | 2.1693 | 2.4650 | 2.1693 |
| Sunlit field local contrast | 12.7135 | 11.9573 | 12.8259 |
| Upper shadow maximum strip step | 15.352 | 14.138 | 13.099 |
| Lower shadow maximum strip step | 17.734 | 16.776 | 20.842 |

**Independent review of 11 · PASS for local readability.** The reviewer saw cooler, more legible grains on the central wall and a dark floor. Local contrast in the selected interior rose about 13.6%. The front lip's 95th-percentile brightness stayed within 0.1 unit of the original. A sunlit patch lost about 5.9% local contrast. The lift reached much of the image.

**Independent review of 12 · Narrow PASS for the upper transition.** The upper shadow above the small pit had a gentler transition while the central floor remained stable. A lower edge became steeper. One view cannot demonstrate consistent contact hardening across distances or sun angles.

The last four rows were selected during independent review and are exploratory. Local contrast averages the horizontal and vertical mean absolute neighbor differences in the interior (x 500–700, y 345–405) and sunlit field (x 1300–1600, y 250–400). Edge measurements use consecutive 10-pixel strips along x in the upper area (x 440–560, y 128–192) and along y in the lower area (x 825–865, y 690–760). Grain placement can affect strip means. [Recompute the observations](review_measurements.py) or inspect [the full profiles](verification/regions.json).

## Verification and limits

- The original 2048 × 1152 PNG matched the [upstream hash](https://github.com/ejacklab/sand.js/tree/b09e1e1477424c9315007f1af0fbae41651ea704/research/sand-study-01). Two captures of each of the three full images matched byte for byte across separate output folders.
- The [13 automated tests](tests/test_workflow.py) cover selection, isolation, validation, retry, tamper detection, cache behavior, empty plans and standard input. A [separate QA run](verification/webgl-smoke.json) exercised the baseline and all 12 modules on a 768 × 896 surface at 640 × 360 output, each at strength 0.5. All 12 probes changed pixels relative to the baseline, accepted a focus change and reset to the original frame for that variant. This tests shader execution at a different scale.
- Tested with Python 3.12.16, Node 24.24.0, Playwright 1.62.0 and Chromium 158.0.8127.0 using SwiftShader. The capture duration includes page content loading, surface generation, draw and PNG transfer. It is unsuitable as a GPU benchmark. Hardware and phone behavior are untested.
- These observations describe one view. There is no automatic realism ranking, reference-image score, combined-effects result or speed claim. All other techniques await their own full-size trials if selected.
