# D3-05 · Verification and independent review

[Decision](README.md) · [Optics](METHOD.md) · [Protocol and follow-ups](PROTOCOL.md)

## Try one interactive lens

Use this branch with [dev 5ec9535](https://github.com/ejacklab/sand.js/commit/5ec95354beaaf555a6479d30abb848071c5f56a4) as its parent. A preview needs Python 3.12, Node on PATH and a WebGL 2 browser. The private check runner is unnecessary for this step. From the repository root run

```sh
cd research/sand-study-01/d3/research/d3-05-depth-of-field
preview=$(mktemp -d)
python3 -B build.py "$preview" combined --radius 32 --taps 64
python3 -B build.py "$preview" combined_filter --radius 32 --taps 52
```

Open the printed HTML file locally. Click or tap sand, move the nominal focus row with the up and down arrows, and use R or a double-click to return to the initial plane. The second page requires a renderable half-float texture. The generated page includes the original engine bundle. Nothing needs to be hosted.

The [builder](build.py) also accepts `off`, `original`, `prototype`, `disc`, `bilateral`, `layers`, `linear`, `pyramid`, `guard`, `selective`, `closest`, `mixed`, `silhouette`, `masked`, `filtered`, `bounded` and `bounded_filter`. Set `--taps` explicitly to match the tables. For the original and prototype it is ignored and the shader uses 52. For the layered methods it splits equally between discs. Silhouette, Masked and Filtered add 12 depth probes. Bounded and Combined both add 13 probes. Combined adds one more fetch at the center. Each of their filtered versions also uses the auxiliary texture. The build accepts other strengths for inspection, but we measured only those listed.

## Reproduce the evidence

Use Linux x86-64 with surfaceless EGL, GLES 3.2, renderable RGBA32F and RGBA16F attachments, DejaVu Sans fonts and the C preprocessor for counting active shader lines. The recorded environment was Python 3.12.3, Node 24.22.3, NumPy 2.4.3, SciPy 1.17.1, Pillow 12.2.0, Mesa 25.2.8 and llvmpipe (LLVM 20.1.2, 256 bits). Allow about 1 GiB for a fresh set of local artifacts. Use an active virtual environment with [SRR 0.1.0](https://github.com/ejacklab/srr/tree/0c0271ca9ef1e723986dc93d0513c0db8c5d0516) installed separately as described in the [D3 guide](../../README.md). Keep its checkout outside the repository.

Start again at the repo root. The first workflow run checks source and syntax. The native experiment then generates the measured images. One writer owns a given output folder. Use a fresh one for changed inputs.

```sh
cd research/sand-study-01/d3
work=$(mktemp -d)
python3 -B workflow.py brief --scene "Dry sand in low sun" --goal "Keep a focused lip clear and a blurred foreground soft"
python3 -B workflow.py run research/d3-05-depth-of-field/plan.json --out "$work/build"
cd research/d3-05-depth-of-field
python3 -m pip install -r requirements.txt
python3 -B evaluate.py "$work/main"
python3 -B compare.py "$work/main"
python3 -B gallery.py "$work/main" "$work/plates"
python3 -B report.py "$work/plates" > "$work/tables.md"
python3 -B diffraction.py "$work/main/closeup" "$work/optical"
python3 -B -m unittest -v
python3 -B evaluate.py "$work/main"
```

Open the local page printed by [the comparison builder](compare.py) to slide between any two full renders. The page reads files relative to the run directory. Choose a row, a pupil radius and two lenses or pupil references. Click Native size for one-to-one inspection. The Refocus links open the corresponding interactive pages at their original focus.

The [run driver](run.py) and [job definitions](trials.py) check the cache, generated pages, six frames per variant, a chart and the pupil views. The [evaluation](evaluate.py) also checks depth picking, subpixel edges, a textured background, scale, the tighter projection, per-region scores and focus motion. Each success records checksums, and each reuse rechecks files. [Report generation](report.py) formats the measurements and counts active, nonblank fragment lines after conditional compilation. The [separate diffraction run](diffraction.py) checks the 32-view control by hash. SRR assembles the two review packets. A reviewer makes the visual judgment. The [unit tests](test_focus.py) exercise the camera, JavaScript bindings and published evidence. To inspect a new run use the generated packets and measurements, including output hashes. Timing samples are machine dependent.

The render uses [the dry draw](../d3-03-planar-reflection/terrain.py) and [GLES helpers](../d3-03-planar-reflection/resolve.py) read-only. Node generates the original seeded height and material arrays. GLES draws 11,796,480 triangles and caches RGBA8 plus a diagnostic position buffer. Only the original RGBA8 texture reaches the study lens. Each method uses the actual fragment extracted from its page, adapted for the GLES output declaration. The offline aperture camera renders fresh geometry at each position. No pool, sky effect or material change is enabled. The private raw cache, full PNGs, generated HTML pages and machine-specific checkpoints stay out of the public tree.

## Verify the browser separately

The project browser launcher failed before page load with a crash reporter socket error. A direct run of headless Google Chrome 146.0.7680.177 using ANGLE SwiftShader succeeded. [The browser test](browser.py) appends a measurement callback after the actual animation frame and reads the auxiliary target settings on the filtered pages. It dispatches synthetic DOM pointer, keyboard and double-click events. Each event compares every RGBA pixel to the previous frame and the initial frame. The test samples a 341 × 192 grid from the original framebuffer, starting at (3,3) every sixth pixel, to compare the initial frame across renderers. It avoids CSS resampling.

From the same folder, with the same shell variables, run

```sh
python3 -B browser.py prepare "$work/main" "$work/web"
for page in "$work"/web/*.html
do
  google-chrome --headless --disable-background-networking --use-gl=angle \
    --use-angle=swiftshader --enable-unsafe-swiftshader --disable-dev-shm-usage \
    --ignore-gpu-blocklist --user-data-dir="$work/profile" --window-size=2048,1239 \
    --virtual-time-budget=6000 --dump-dom "file://$page" > "${page%.html}.dom"
done
python3 -B browser.py verify "$work/main" "$work/web" > "$work/plates/browser.json"
```

The first implementation requested two unexported constants from the study's selected Three.js r188 bundle. The page still ran, but Closest 64 differed from GLES by 0.983 levels on the browser grid. [The setup block](pyramid.js) now falls back to the pinned [texture constants](https://github.com/ejacklab/sand.js/blob/5ec95354beaaf555a6479d30abb848071c5f56a4/src/constants.js) for half-float (1016) and trilinear mip filtering (1008). The browser verifies both settings, mip generation and target size. Closest 64 then differed by 0.180 levels. The initial taps at x = 0.25 and 0.75, y = 0.60 had equal depth codes. The final test selects x = 0.25 and 0.30 at y = 0.40 on opposing sides of the bank. The legacy lenses respond only to row.

## Reading the measurements

The [scorer](score.py) measures mean absolute displayed RGB error over channels on a 0–255 scale. The edge, stripe and point targets use a linear signal normalized to white. Higher numbers in an error column mean greater disagreement with that particular reference. We do not use a weighted realism score.

| Evidence | How to read it |
| --- | --- |
| [Frame data](evidence/results.json) | The first three digits in a case give the focus row in thousandths. The suffix gives pupil radius. Each method records SHA-256, luma contrast relative to pinhole in the focus mask, changes from its corresponding legacy control and comparisons to 32 and 128 subviews. |
| [Region masks](score.py) | Sample the nearest visible terrain position at display centers. The interior excludes 20 px on all sides and contains 2,232,896 pixels. The 126,400 margin pixels are reported separately. Foreground and background require a signed radius above 2 and below −2 px respectively. An empty band is null. Focus means absolute radius ≤0.5 px. Gradient averages absolute horizontal and vertical differences with both endpoints in that mask. Luma uses weights (0.2126, 0.7152, 0.0722) on displayed RGB. |
| [Boundary and highlight data](evidence/results.json) | A 3 × 3 target depth range above 40 units, sampled to display centers and expanded by 3 px, selects 17,265 interior pixels. The top 1% of pinhole luma selects 22,499 interior pixels, including bright diffuse sand. Bias is signed candidate minus reference luma there. The specific D3-02 sample is at (1557,384). |
| [Reference records](evidence/references.json) | Individual geometry view costs include draw, readback and accumulation. Setup and export are excluded. The half difference compares non-overlapping deterministic pupil sets. The convergence field in the frame data compares 32 and 128 at the initial wide setting. |
| [Point and edge chart](evidence/chart.json) | At 2048 × 1152 and .352/32, 88 white unit points at Z = 4550 estimate energy, axis ratio, equivalent disk radius from the second moment, empty fraction below 10⁻⁶ and coefficient of variation within 80% of the ideal radius. Spill counts energy beyond radius + 1 px. This chart bypasses the shoulder, gamma and dither. |
| [Two-plane edge](chart.py) | A white near half-plane at Z = 4550 should spread across dark focused sand. For signed pixel offset x from the edge, u = clamp(x/r, −1, 1). The ideal fraction is (acos u − u√(1−u²))/π. Spread averages the first 20 background pixels. Edge error uses 40 columns and 180 rows. Reversals count upward jumps over 0.01 in the averaged profile. The separate sharp white edge faces a dark far plane at Z = 6670. Leakage measures its first six dark columns. Loss measures the six white columns. |
| [Shifted edges](evidence/phase.json) | The real 3031 × 1704 grid puts a white-to-black step at 33 positions spaced 77 cache texels apart. Compare the twelve nearest display columns in rows 60–179 to the pinhole. This includes the resampling footprint. |
| [Textured edge](evidence/texture.json) | Behind focused white, the dark-to-bright sinusoid has mean 0.5 and amplitude 0.4. Integrating it across a circular pupil scales that amplitude by 2J₁(v)/v with v = 2πr/6. Compare six columns immediately behind the sharp lip to columns 60–65 px away over 180 rows. With the lip at Z = 5400 start instead at 3.5 px, beyond its projected 2.315 px radius. The far sinusoid has no horizontal variation. Integrating each vertical chord of the unit disc gives the stated Bessel response. |
| [Interaction data](evidence/interaction.json) | Seven interleaved warmed post draws with glFinish, excluding readback. Nearest-rank p95 is the largest of seven. Sweep times include uniform setup. Step and second differences are average absolute changes and changes of changes, over displayed channels. These include intended focus motion. They are sensitive to noise but cannot isolate perceptual flicker. |
| [Picking](evidence/picking.json) and [browser](evidence/browser.json) | The selector test compares actual GLSL to the nearest visible sample at every display center. Browser event pairs give changed pixel counts versus the last frame and initial frame. The 17-position ramp runs in GLES, giving 16 adjacent pairs and 15 second differences. |
| [Scale](evidence/scale.json), [grain](evidence/closeup.json) and [diffraction](evidence/diffraction.json) | The scale study fixes the field of view. Its label `macro` means the 0.203× close-up assumption. The grain study has a separate 5× projection. The diffraction result is a local sensitivity check at the latter scale. |

## Review and interpretation

COO2 supplied optical references and questions. A separate agent implemented the physical camera comparator. The lead selected the control plan, implemented each post-process and ran the checks. The reviewer did not implement the methods.

The early review verified 178 artifact hashes from 26 SRR checks and 17 further artifacts from focus picking, scale, macro and scoring. The reviewer independently reconstructed the depth band and focused gradient, inspected the crops and identified the subpixel erosion case. A follow-up verified 246 artifacts and compared the six 128-view boundary bands. The last review checked the new stripe samples, shifted-edge measurements and real image comparisons.

| Question | Independent finding | Decision |
| --- | --- | --- |
| Can the cache pick depth at the clicked pixel? | PASS for nearest depth. No display center missed by more than one depth code. Bilinear selection failed on 1,212 centers. | Use nearest visible texel depth and retain continuous color sampling. |
| Can A alone represent a soft foreground? | FAIL. The unmodified disc spread essentially no foreground onto the focused side. | Keep the control. Estimate the foreground radius and check visibility. |
| Does the layered filter repair the edge? | Conditional PASS on the aligned chart. Moving the edge to cache x = 1515 raised focused-side loss to 13.84%. | Test 33 placements. Make the center correction independently testable. |
| Does a radius estimate alone preserve blur? | FAIL. A 2.315 px projected lip could sharpen a wall more than 6 px away. | Bound the search result with a further sample. Preserve the overreach experiment. |
| Is the final change stable under sampling position? | PASS. Each Combined variant improved 11 of 33 placements and tied 22. At most 45 pixels per frame changed from Bounded. The worst mean boundary regression was 0.000135 level. | Accept the center change relative to Bounded. The separate reach correction costs 0.101 level relative to Masked 52 at .180 and radius 12. |
| Which variant should represent the tested sand? | PASS for Combined 64 and 52. Both improved on the plain disc with the same number of color taps across all six boundary bands. The 64-color variant was best among the three final options there. | Prefer 64 for detail, 52 when constrained. The comparison includes extra depth reads. |
| Does linear prefiltering always help? | PASS for isolated point energy, FAIL as the primary choice. Combined + filter increased boundary error over Disc 52 at .352 and .750 at radius 12. | Keep the filtered version for isolated glints. |

The reviewer integrated chords of the unit circle independently. For the six-pixel stripes the predicted transfer was −0.12819 and the standard deviation was 0.03626. The saved 36-row samples of the partly defocused case yielded errors of 0.00899, 0.00813 and 0.00518 for Combined 52, 64 and filtered 52. Measurements over the full 180 rows were 0.00885, 0.00841 and 0.00512.

## Limits of the checks

A comparison against the original public PNG is useful for detecting scene changes. The native original replay differs by 0.1973 mean RGB levels, with p95 of 1 and a maximum of 107. A zero-pupil camera differs from the dithered off control by mean 0.574 and maximum 2. A few cross-renderer pixels remain far apart. All numerical rankings use the same native renderer. We did not test hardware GPU timing, mobile or touch hardware, operating-system input latency, live camera motion, changing lighting, a measured optical system or a matched photograph.

The controlled reference models a thin lens with finite, structured sampling. It can contain repeated edges. The postprocess uses only the front layer, so missing surfaces, view-dependent glints, depth clamping and off-screen samples remain limitations. All budgets and probe thresholds are for this single camera. One depth search direction cannot resolve every occluder. The charts deliberately stress cases that occupy very few pixels in the sand.

## Execution notes

The D3 workflow produced baseline and prototype pages byte-for-byte identical to the two wide-setting controls used here. The first generated cache and a fresh draw produced identical RGBA8 and world-position array hashes. In the last wave the renderer recomputed all 162 earlier frames and compared each PNG byte-for-byte to the retained image before accepting it. This allowed sharing identical PNG files across local state directories. The final three variants added 18 independent frames. Checkpoint reuse is a separate test. The 45 checks through the first visual review cover one terrain cache, 30 lens variants, one chart and 13 reference images. The subsequent seven measurements plus the separate diffraction check bring the total to 53.

On replay, all 52 main SRR records were reused. A separate pass validated 321 artifact checksums against those records, including all 180 comparison frames. The diffraction check also repeated with the same outputs.

The checked browser set covers 20 pages including all three controls, all three initial approaches and the recommended variants. Each page rendered at 2048 × 1152. Both resets restored every pixel and no WebGL context was lost. The sampled p95 difference from the native renderer was one channel level for every page. The comparison viewer was exercised in Chrome with all six row/strength settings, swapping, a 35% divider, native size, fit and a pointer to the filtered live page. It displays the original full PNGs and can switch to either 32 or 128 subviews.

The full three.js test suite was outside this isolated study. The repository's JavaScript linter was unavailable in the local package cache. Node syntax checks covered the setup fragment and every generated study script. The browser replay covered the setup and controls in their actual bundled context. Both recommended HTML previews also rebuilt with the private SRR checkout absent from the Python import path and matched the checked pages byte for byte.
