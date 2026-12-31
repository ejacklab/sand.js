# Verification record · 31 December 2026

## Reproduce the comparisons

Start at [dev 417d63f](https://github.com/ejacklab/sand.js/commit/417d63fb5a3ba944570e16b5edd9158598de777d) plus this research folder. The public sources contain no private runner implementation. Install the separate [SRR 0.1.0 checkout](https://github.com/ejacklab/srr/tree/0c0271ca9ef1e723986dc93d0513c0db8c5d0516) in your environment. The original [workflow guide](../../README.md) describes that dependency.

The recorded environment used Linux x86-64, Python 3.12.3, Node 24.22.3, NumPy 2.4.3, Pillow 12.2.0, SciPy 1.17.1, Mesa 25.2.8 llvmpipe (LLVM 20.1.2, 256 bits), OpenGL ES 3.2 and DejaVu Sans. The native path needs libEGL.so.1 and libGLESv2.so.2, surfaceless EGL with a no-config ES 3 context and a renderable RGBA32F attachment. Use one writer and a fresh state directory for changed code, drivers or inputs. Allow about 1 GiB for intermediate files.

From the repo root with that environment active, the following commands reproduce the selected source build and all measurements. Keep the output outside the public checkout. Inspect the final review packet for each pitch.

```sh
cd research/sand-study-01/d3
work=$(mktemp -d)
python3 -B workflow.py brief --scene "Wet bank in main hollow" --goal "Reflect banks without covering sand"
python3 -B workflow.py run research/d3-03-planar-reflection/plan.json --out "$work/build"
cd research/d3-03-planar-reflection
python3 -B -m pip install -r requirements.txt
python3 -B run.py "$work" .4 .25 .65
python3 -B gallery.py "$work" "$work/plates" .4 .25 .65
python3 -B -m unittest -v
python3 -B run.py "$work" .4 .25 .65
```

The first workflow invocation performs the upstream JavaScript syntax and source checks only. The native run then renders all modes independently, verifies input hashes and outputs a review request per stage. Results contain timings, so compare fields rather than file identity between machines. The unit tests cover the published records, actual shader response and a synthetic ray hit and miss. The new run checks generated measurements directly in [measure.py](measure.py). [Gallery generation](gallery.py) checks that the ten native crops on each plate survive lossless encoding byte for byte.

## How close is the replay?

Headless Chrome failed during startup in this session. The crash reporter could not set a socket option and a second launch failed in the browser's sandbox host before any page loaded. Browser execution is unverified. The offscreen path uses Node for the original seeded height and tint generation, the original instanced tile indexing and terrain shaders, and the original 52-sample focus and tone mapping shader. The camera and framebuffer setup are reproduced in Python. No shader from another D3 module is selected. The frozen [Study 01 image](../../../Sand-Study-01.png), source, offline page and all original D3 files remain unchanged.

- The dry 2048 × 1152 replay at .40 differed from the published PNG by mean 0.1973 RGB levels. The 99th percentile was 2. The maximum was 107 and 3,104 of 7,077,888 channels differed by more than 10. Cross-renderer outliers remain unexplained. All ranking comparisons use the same native renderer.
- [Direct depth-tested Module 03](original.py) compared with the independently reconstructed plane at the original angle changed 11 displayed pixels with reflection off and 12 with reflection on. Peak errors were 3 and 4 levels respectively. The matched replay is used on all plates to keep the compositing path consistent. These small differences preclude a bit-exact equivalence claim.
- An initial compile of the native post pass failed because the output variable shadowed a shader local. Renaming the output fixed the compile without editing Study 01. The initial partial checkout also supplied placeholder text for the empty module initializer. All local study inputs used in this run were checked against the repository's Git blob IDs.

## Evidence and interpretation

[The driver](run.py) submits four terrain jobs, fourteen separate modes, measurements and one review-triggered filter check per pitch. [Terrain checks](passes.py) and [frame checks](render.py) run serially. Repeating all three pitches reused all 60 checkpoints. A fresh run at .40 reproduced the fourteen main image hashes, the centered-only frame and the geometry record exactly. The B1 terrain draw median moved from 339 to 242 ms on the repeat, reinforcing the timing caveat. A named directory holds one experiment version. Input changes require fresh state so an old decision remains inspectable. Failed, partial or altered state should be retained separately. Full images, raw floating-point attachments and absolute paths live only in private run directories. Published JSON contains measurements, timing samples and frame hashes.

Each target is 3031 × 1704 before focus. The display mask samples the nearest target center for each of the 2048 × 1152 output pixels. Interpolated edges need not coincide exactly with this mask. The pre-focus mask intersects eye rays against the bounded pool above visible sand. Shallow means vertical bed depth at most four scene units. Shore means water at most three target pixels from any non-water center. Dry controls use the same mask for location. The damp measurement considers changed exposed pixels in the mask's bounding box padded by 48 target pixels. The shader also darkens adjacent grains outside that crop. Their count is recorded. All reflection variants match the appropriate off control across the entire exterior before focus.

| Record field | Definition |
| --- | --- |
| control_mae | Absolute channel difference from wet off, or original off for the original pair |
| smooth_mae, bank_mae | Display error versus full-size smooth, over water or its reflected bank subset |
| matched_mae | Error against a full-size implementation with corresponding filter width |
| display_max, display_changed | Worst displayed channel difference in water, and count of all changed display pixels against smooth |
| shore_raw_mae, inner_raw_mae | Encoded RGB error versus smooth before focus, split by shore distance |
| shore_step | Mean absolute encoded luma step across horizontal and vertical water boundaries, including foreground occlusions |
| hf, shallow_hf, interior_hf | Mean absolute adjacent decoded luminance change within each region. Luma weights are 0.2126, 0.7152 and 0.0722 |
| outside_hash, distant_changes | Digest of pre-focus RGBA outside water, and display changes farther than 21 pixels from water relative to the corresponding off control |
| ms, resolve_ms, focus_ms | Individual terrain, water and lens draw samples with glFinish. Exclude setup, uploads, clears, readback and export |

The [pre-capture plan](PROTOCOL.md) anticipated CPU composition. The executed water pass runs GLSL in software GLES. There is no additional CPU image blend to time. The full-size mirror is a spatial sampling reference for smooth water. It shares shading assumptions with the candidates. Independent ray intersection checks geometry, while filter-matched measurements distinguish sampling error from the deliberately different blur.

## Independent review and lead decision

COO2 provided literature research only. A separate implementer built the terrain replay. The lead designed the controls, implemented the water methods and ran the comparisons. A reviewer who did not implement the experiments checked 165 original artifact hashes, all 30 lossless crops and the three later filter controls. The reviewer independently reconstructed wet, sky, full mirror and cropped colors over 138,961 water samples. Their maximum pre-focus discrepancy was one level. The dry control rectangle x [1250,1650), y [100,400) matched in all 36 inspected frames. The reviewer challenged an initial two-variable filter change, prompting the centered-only test, and tested twelve unchanged and twenty-four altered preflight inputs.

| Question | Independent verdict | Lead decision |
| --- | --- | --- |
| Does A reflect nearby banks? | FAIL | Reject for the hollow. Retain as a distant-sky fallback. |
| Can B preserve local placement? | Conditional PASS | Retain for less sensitive views. The low-angle contact fails. |
| Can B1 keep the smooth reflection? | PASS | Prefer for small still pools. |
| Does C avoid shore artifacts? | FAIL | Keep the negative result and narrower C1 comparison. |
| Does C2 reduce the bright rim? | PASS for rim reduction | Optional for a softer look. It loses detail. |
| Is this calibrated real wet sand or evidence of device speed? | BLOCKED | No such conclusion. |

No mobile, hardware GPU, WebGL integration, motion, refocus interaction, changing tide, multiple water heights, real wet reference capture or sustained thermal test was performed. The cropped result applies to the tested stationary, fully visible pool. Stop the current wave here. The remaining uncertainty needs new reference or hardware evidence.
