# D3-03 · Where should sand reflect the bank?

**Use a cropped, full-detail planar mirror for a small, still pool.** Keep the bed visible through shallow water and let the raised grains break the waterline. Damp sand above the waterline retains its relief. Keep the original Study 01 for a dry scene.

The strongest evidence comes from the lowest view. Only a thin strip of water is visible, and every sampled reflection ray there hits sand. A sky approximation paints a bright stripe. A broad blur pulls the sky across the bank. The cropped mirror reproduces the full-size mirror there exactly. At the two higher angles its largest displayed water error is one RGB level.

This is a research recommendation for a still pool. The comparison measures geometric and sampling accuracy against a controlled renderer. No matched photograph establishes absolute realism.

[Pre-capture plan and follow-ups](PROTOCOL.md) · [Optics and original sources](METHOD.md) · [Reproduction and independent review](VERIFY.md)

![Ten native-size views of the same hollow at the original camera setting](evidence/pitch-0.4.webp)

**Reading the plate.** Study the thin band beneath the far wall. In A the sky reaches the bank. In B the darker reflected wall separates it from the sky. In C a bright rim appears along the wall. Compare C2 and B1 for the trade between a soft and a distinct silhouette. The near lip should stay sharply sunlit. The first two rows separate dry sand, the new reflection-off control and the old pool with reflection off and on.

| Camera elevation | Native comparison | Measurements and raw timing samples | Water pixels on screen | Of those, reflected bank |
| --- | --- | --- | ---: | ---: |
| 14.5° | [Low view](evidence/pitch-0.25.webp) | [Pitch .25](evidence/pitch-0.25.json) | 797 | 797 |
| 23.6° | [Original view](evidence/pitch-0.4.webp) | [Pitch .40](evidence/pitch-0.4.json) | 15,771 | 10,289 |
| 40.5° | [High view](evidence/pitch-0.65.webp) | [Pitch .65](evidence/pitch-0.65.json) | 46,891 | 2,540 |

## D3 · What changed

Each pair below gives **change from wet reflection-off / error against a full-size smooth mirror** in mean absolute 8-bit RGB levels over visible water after focus. Smaller second values mean closer sampling of that specific smooth model. The first value measures contribution without rewarding brightness. A rough surface has a different intended appearance.

| Independent run | 14.5° | 23.6° | 40.5° |
| --- | ---: | ---: | ---: |
| Wet bed, reflection off | 0 / 1.14 | 0 / 9.13 | 0 / 10.67 |
| A · Distant sky | 42.97 / 42.78 | 26.68 / 17.69 | 11.43 / 0.76 |
| B · Half-size planar | 2.64 / 1.68 | 9.18 / 0.37 | 10.66 / 0.05 |
| C · Filtered planar, σ 3 | 13.61 / 13.44 | 10.75 / 2.76 | 10.75 / 0.38 |
| C1 · Narrower, σ 1 | 6.01 / 5.32 | 9.53 / 0.94 | 10.68 / 0.12 |
| C2 · Centered taps restricted to water | 1.05 / 0.32 | 9.15 / 0.50 | 10.70 / 0.09 |
| **B1 · Cropped full-detail planar** | **1.14 / 0** | **9.13 / 0.00004** | **10.67 / 0.00003** |

- **Original probe.** With its own constant-bed control, turning reflection on changed water by 3.16, 8.10 and 6.35 levels. Its distance from the new smooth reference was 12.15, 8.19 and 5.86 levels. That difference also includes the bed and Fresnel changes. Switching from dry to wet cannot attribute any one effect.
- **A failed the local bank test.** At 40.5° the overall 0.76 error hides a 13.45 error on the bank alone. A is an inexpensive option for open sky when the local silhouette is unimportant.
- **B preserved most structure.** At 14.5°, 40 of 1,685 nearest mirror samples saw sky in place of the bank. The half-size method reached a 30-level displayed error there. B1 changed 0, 2 and 4 displayed pixels across the three entire frames compared with the full-size reference. Retain B if simpler integration matters more than close contact.
- **C failed at the shore.** At 23.6° the first three target pixels of water had mean pre-focus error 4.59 for C, 2.49 for C1 and 0.29 for C2. C2 softened the reflected silhouette. Use it only when that softness is intended. Against equally filtered full-size renders C2 achieved 0.098, 0.119 and 0.026 levels. Even a well-sampled blur can model the wrong surface.
- **Why C2 helped.** Centering taps and keeping every sample produced errors 5.732, 0.938 and 0.109. Rejecting samples outside visible water with the same centers reduced them to 0.321, 0.497 and 0.090. [One-change experiment](snap.py) · [Results](evidence/centers.json).
- **Submerged and exposed grains.** At 23.6° shallow neighbor variation rose from zero with the old constant bed off to 0.00109 with the new bed off and 0.00117 with B1, in decoded linear luminance. Across 14,874 changed pixels of exposed sand in the measurement crop, mean encoded luma fell from 18.99 to 16.33 and neighboring contrast from 1.57 to 1.43. The darkening is an artistic approximation. No reflection variant altered the exposed pixels before focus. No water pixel clipped after focus.

## D1 · Cost of a second view

These are independent terrain draws with software OpenGL ES. Values are **median / nearest-rank p95 milliseconds** from five synchronized draws after one warm-up. The p95 is the maximum of five. No browser or device frame rate is implied.

| View | Eye | Half mirror | Full mirror | B1 window | B1 pixels |
| --- | ---: | ---: | ---: | ---: | ---: |
| 14.5° | 839 / 886 | 673 / 729 | 696 / 731 | 399 / 410 | 1068 × 185 |
| 23.6° | 792 / 1053 | 472 / 491 | 526 / 561 | 339 / 356 | 1068 × 290 |
| 40.5° | 646 / 668 | 392 / 524 | 329 / 415 | 300 / 324 | 1069 × 471 |

At 23.6° each terrain pass submits 11,796,480 triangles. A needs only the eye pass. B and C add one more draw with the same triangle count. B1 uses 309,720 mirror pixels, 24.0% of B's 1,290,780 and 6.0% of full size. With RGBA8 and a four-byte depth allocation the corresponding mirror targets would be 2.36, 9.85 and 39.40 MiB. The harness also allocates diagnostic world positions and loads reference textures for comparisons. These estimates describe a single method's needs, excluding diagnostics, driver padding and cached inputs.

| Water pass at 23.6° | Wet off | A | B | C | C1 | C2 | B1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Median ms | 9.36 | 10.20 | 8.78 | 20.38 | 13.60 | 14.99 | 10.92 |
| p95 ms | 14.48 | 12.93 | 15.83 | 27.42 | 14.49 | 17.01 | 15.29 |

The high view's half-size draw ran slower than full size. Geometry work persists, samples are few and host load varied. Treat target area and triangle counts as the reliable cost distinctions. The 52-sample focus pass stays separate. Its per-run timings are in the linked records.

## D2 · What an agent must build

The common [water shader](water.glsl) reads the bed and world position. Every candidate uses the same final mix and focus. Counts below describe additional reflection logic in this experiment. They are proxies for implementation effort. No timed agent builds were run.

| Method | Extra mirror input | Shader lines for lookup, excluding directives and comments | Additional decisions |
| --- | --- | ---: | --- |
| A | None | 2 | Choose distant radiance |
| B | One color target | 2 | Reflect camera, clip, set scale and reverse horizontal UV |
| B1 | One smaller target and pixel origin | 3 | Also project four corners, pad bounds and shift viewport |
| C / C1 | Same as B | 14 | Set kernel radius and width, decode and normalize samples |
| C2 | Same as B, also consult existing world data | 17 | Center samples, reject dry taps and handle empty support |

All selected runs compiled and the same inputs reused all 60 SRR records. The largest source of complexity is the measurement harness. A browser implementation can reuse the [existing camera and clip](../../modules/d3_03_planar_reflection.py), adding the [projected bounds](terrain.py) and the selected shader path. Test depth reconstruction, target lifetime and camera changes on the intended hardware before adoption.
