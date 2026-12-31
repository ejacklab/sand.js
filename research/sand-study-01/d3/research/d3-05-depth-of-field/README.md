# D3-05 · Where should sand fall out of focus?

**For this close view, use the axial lens with a foreground reach check and 64 color samples (`combined`).** The bank stays distinct at focus, the near and far grains soften, and the visible foreground can overlap sharper sand. At the initial focus its average error against 128 pupil views fell from 3.71 to **1.38** displayed RGB levels. At depth boundaries it fell from 6.83 to **2.90**. Focused contrast went from 79% to **96%** of pinhole. These are measurements against a geometric camera on the same terrain. A matched photograph is still missing.

Use the 52-sample version to reduce work. For isolated, very bright glints try the [filtered variant](#when-point-highlights-matter), which keeps more of their energy. For the distant landscape in this study **turn DOF off**. The original study and shared probe remain intact. [Build a local full-frame comparison](VERIFY.md#reproduce-the-evidence) to drag a divider between any pair, then open either interactive lens.

[Original view](../../../Sand-Study-01.png) · [Decision rules and follow-ups](PROTOCOL.md) · [Optics, algorithms and sources](METHOD.md) · [All measurements](MEASUREMENTS.md) · [Run a preview and see independent review](VERIFY.md)

![Matched bank, distant grains and near grains for the controls, three candidates, refinements and the 128-view aperture](evidence/study.webp)

Look at the bright lip against the dark hollow in the first column. At the same focus the original softens that lip and keeps more texture in the distance. The prototype can leave a crisp contour even when the entire bank should blur. Compare the two sides of the bank as the focus moves below. Open the plates at native size to inspect individual grains. “Combined + filter” uses 52 color taps.

## Split

The [original lens](../../../study.js#L247-L297) samples one depth and radiance buffer, reusing the terrain to refocus. Its radius never reaches zero. It also treats the world-Z depth code as a distance, even with a pitched camera. The [Module 05 prototype](../../modules/d3_05_dof.py) suppresses contributions across a depth jump. That addresses one direction of leakage. It cannot reveal hidden colors or spread an out-of-focus object onto a focused neighbor by itself.

COO2 investigated physical optics. A separate implementer built an [off-axis aperture camera](aperture.py). The lead chose tests, built the post-processors and ran the comparisons. An independent reviewer challenged the per-pixel focus selection, shifted an edge between cache samples and identified a case where a partly blurred lip could sharpen the background. Those findings led to new experiments. Only [Module 05](plan.json) was selected through the D3 workflow.

## Run · D3 comes first

The same seed, geometry, camera center, lighting and resolution are used throughout each comparison. We varied focus row and pupil radius. The no-blur control preserves the cache, tone mapping and dither. The original 52-tap pass and the full-strength prototype are untouched at the wide setting. For the weak setting only their slopes are scaled by 12/32. The labels 12 and 32 describe **pupil radius in scene units** for the physical lenses. The legacy slopes have no calibrated f-number.

Three fresh 32-tap alternatives share a signed circle of confusion derived from axial depth. A gathers a circular disc at the receiver. B suppresses cross-depth samples. C separates an estimate of nearer coverage from the base disc. We measured them against actual mesh views through a round pupil. The table shows mean absolute 8-bit RGB differences at row 0.352 and radius 32. Lower is better except in the contrast column, where the aim is 100%.

| Lens | Interior | Boundary | Near | Far | Highlights | Focused contrast |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Off | 15.45 | 20.48 | 19.13 | 18.51 | 41.82 | 100.0% |
| Original 52 | 3.71 | 6.83 | 2.46 | 7.57 | 8.58 | 78.7% |
| Prototype 52 | 3.76 | 12.25 | 2.50 | 7.71 | 8.76 | 78.5% |
| A · Disc 32 | 1.79 | 4.63 | 1.82 | 1.80 | 2.39 | 96.0% |
| B · Bilateral 32 | 1.83 | 10.40 | 1.84 | 1.97 | 2.59 | 96.0% |
| C · Layers 32 | 2.70 | 8.10 | 3.11 | 2.87 | 3.48 | 96.0% |
| Disc 64 | 1.39 | 4.28 | 1.21 | 1.44 | 1.90 | 96.0% |
| Combined 52 | 1.47 | 2.95 | 1.35 | 1.47 | 2.01 | 96.2% |
| Combined 64 | 1.38 | 2.90 | 1.22 | 1.40 | 1.90 | 96.2% |
| Combined + filter 52 | 1.52 | 3.29 | 1.27 | 1.80 | 2.31 | 96.2% |

The original already does well on some near sand. Correcting the camera made its largest difference behind focus. The prototype nearly doubled boundary error at this setting even though it stopped the synthetic leak. B had much the same problem. C let blurred foreground spread, but dividing 32 taps between two discs left visible speckle. Increasing the disc budget helped fine noise. It could not fix visibility or restore point energy.

### Moving the focus

![Matched bank at three focus distances, with a full aperture control](evidence/rack.webp)

Each cell below gives **interior / boundary** error against 128 pupil positions. The central rectangle contains 2,232,896 pixels and the boundary band contains 17,265. Reference and mask definitions, margin errors, bright pixels and peaks are in the [full tables](MEASUREMENTS.md) and [frame records](evidence/results.json).

| Row · R | Original 52 | Prototype 52 | Disc 64 | Combined 64 | Combined + filter 52 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.180 · 12 | 2.90 / 4.65 | 2.92 / 6.74 | 1.51 / 3.71 | 1.51 / 3.28 | 1.64 / 3.40 |
| 0.180 · 32 | 2.79 / 4.23 | 2.89 / 12.70 | 1.60 / 5.72 | 1.58 / 3.11 | 1.59 / 3.52 |
| 0.352 · 12 | 2.62 / 4.52 | 2.64 / 6.15 | 1.55 / 3.38 | 1.55 / 3.18 | 1.67 / 3.49 |
| 0.352 · 32 | 3.71 / 6.83 | 3.76 / 12.25 | 1.39 / 4.28 | 1.38 / 2.90 | 1.52 / 3.29 |
| 0.750 · 12 | 4.88 / 9.85 | 4.92 / 15.07 | 1.38 / 3.35 | 1.38 / 2.81 | 1.56 / 3.75 |
| 0.750 · 32 | 7.28 / 16.56 | 7.38 / 27.67 | 1.43 / 3.66 | 1.41 / 2.79 | 1.48 / 3.14 |

The wide far-focus setting exposed a failure hidden by the frame average. The original beat Disc 64 at the boundary, 4.23 versus 5.72. In one place a dark receiver used a 1.8 px radius while the bright lip extended 3.5 px. The [follow-up shader](silhouette.glsl) estimates the lip radius with 12 probes. It keeps the receiver blur behind a sharp edge, checks whether the nearer surface reaches the pixel and gives a focused center texel precedence over an interpolated depth between surfaces. The final change affected at most 45 pixels per frame at 64 color taps. We kept it because of the controlled subpixel test.

**What remains wrong.** In that far-focus view the peak channel error rose from 109 in the original and 117 in Disc 64 to 130 in Combined 64. At (383,122) the new lens produces (64,48,38) against (131,88,60). Yet across the 13 × 13 patch around the same pixel its error falls to 3.42 from Disc 64's 4.13. At the initial focus a bright overshoot remains at (650,467). These [recorded spots](evidence/results.json) are why average error alone cannot establish correct visibility.

![At fixed focus the same near grains soften as pupil radius increases](evidence/strength.webp)

The 32-view and 128-view controls at the initial wide setting differ by 1.27 levels on average. Their respective split-half differences are 4.65 and 1.36. Differences between 52 and 64 taps are small beside this sensitivity. The ordering at the tested settings supports 64 as an option, with no claim that a viewer could always tell the two apart.

### Where the experiments failed

![A focused white foreground and a partly blurred one in front of the same striped background](evidence/stripes.webp)

The stripes are meant to remain blurred right up to a focused white edge. A uniform dark background alone missed this failure.

- The first silhouette search shrank the background disc to zero near the sharp lip. Stripe error reached 0.298 on a 0–1 scale, versus 0.008 away from it. Masking sharp foreground taps brought that error to 0.010 at 52 color taps.
- Moving the lip in front of the focus plane exposed a second error. The search could select a lip 11 px away although its blur extended just 2.3 px. Checking reach reduced error from 0.136 to 0.009 on exposed stripes. See the [stripe measurements](evidence/texture.json).
- On a [shifted edge](evidence/phase.json), a mixed center depth darkened the white side. The final center correction brought loss from 15.11% back to the 7.61% already present with DOF disabled. Across 33 placements, mean absolute error relative to pinhole fell from 1.35% to 0.28% of white.
- On the layered branch, changing only the sample count left 58% of the 64-tap point interior empty. Decoding before interpolation restored energy. Using the mip pyramid filled the holes but spread the point. A depth guard reduced leakage but sharpened a distant contour. Relaxing rejection on the far side helped the sand and raised chart leakage to 3.84%. Checking all four contributing depths brought that back to 0.12%. These intermediate methods remain runnable.

### When point highlights matter

![A blurry white foreground edge and the response to a defocused point, enlarged three times](evidence/points.webp)

The point signal is amplified for display. The [linear measurements](evidence/chart.json) use 88 isolated unit points. A projected uniform pupil should have unit energy, 9.64 px equivalent radius and no empty interior. The ideal near edge spreads an average 0.1021 of white over the first 20 pixels beyond the geometric silhouette.

| Lens | Energy | Radius px | Empty | Spread | Leak | Edge error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original 52 | 0.442 | 7.25 | 12.8% | 0.0049 | 7.830% | 0.0625 |
| Prototype 52 | 0.442 | 7.25 | 12.8% | 0.0000 | 0.000% | 0.1021 |
| Disc 64 | 0.444 | 9.64 | 19.9% | 0.0000 | 16.843% | 0.0536 |
| C · Layers 32 | 0.440 | 9.61 | 78.6% | 0.0975 | 0.010% | 0.0151 |
| Mixed 64 | 1.000 | 10.04 | 0.0% | 0.1018 | 0.118% | 0.0094 |
| Combined 64 | 0.444 | 9.64 | 19.9% | 0.0984 | 0.002% | 0.0048 |
| Combined + filter 52 | 1.000 | 9.82 | 0.0% | 0.1027 | 0.078% | 0.0037 |

The original and unfiltered lenses square **after** bilinear interpolation of square-root color. That loses energy around a narrow bright source. For ordinary sand, the sparse bright pixels in the image had lower error with the unfiltered corrected lens. For a near-black scene with isolated pinpricks, the point test favors prefiltering in linear light. The filtered choice still broadens the disc and loses some contrast. No lens can recover radiance clipped by the original cache.

### Individual grains, air and landscape scale

![The same grain at five times the projection scale, with front and rear detail](evidence/grain.webp)

The [grain comparison](evidence/closeup.json) tightens the projection around the [Module 02](../d3-02-pbr/README.md) sample at (1557,384). At an assumed 0.1 mm per unit this is about 1.007× magnification at nominal f/32. The basic 52-tap axial disc reduced mean error against 32 views from 10.05 to 1.16. Mean neighboring luma differences in the central 72 × 72 patch were 4.69 pinhole, 4.73 disc and 4.60 reference. In front they were 4.83, 2.15 and 2.03. The field still shows faceted grain relief. The reference halves differ by 2.36 levels and faint repeated contours remain. This comparison tests the basic disc. It does not rank every refinement at macro scale.

![Same geometric close-up and an estimate of diffraction at 550 nanometres](evidence/diffraction.webp)

The geometric result may look too sharp for a physical macro lens. At this assumed magnification, a [diffraction sensitivity check](evidence/diffraction.json) gives a 4.90 px diameter to the first dark ring. A normalized ideal kernel reduced central gradient from 4.60 to 3.34. This illustrates the trade between defocus and diffraction when stopping down. It omits real lens aberrations and wavelength-dependent sensor response.

![Matched distant-grain control, with synthetic airlight and at landscape scale](evidence/distance.webp)

The [scale tests](evidence/scale.json) hold the field of view fixed. With a 36 mm image width, 0.1 mm per unit and f/16 the largest radius is 9.85 px. With 1 mm per unit and f/2 it is 9.29 px. At 100 mm per unit, f/8 and 574 m focus the maximum is just 0.024 px. Disc 52 changes the landscape by 0.11 levels on average. Leave it off at that scale or when comparing shape and material. These are hypothetical physical scales of the same terrain.

[Module 01](../d3-01-volumetric-lighting/README.md) recommends clear air here. A separate [airlight diagnostic](scale.py) applies exponential attenuation to a copy of the cache. The far-patch gradient fell from 18.31 to 3.31 with Disc 52 alone. With haze already present it fell from 10.84 to 2.06. The sampled grain retained 14.58 of 14.95 with clear air. Avoid stacking heavy haze and blur when distant texture matters. [Module 03](../d3-03-planar-reflection/README.md) raises a separate issue for wet scenes. A water surface and its reflected bank can have different focal depths. This dry single-layer test gives no basis for treating both as one surface.

## D1 · Computational usage

These are synchronized post-process draws on **software GLES**, excluding readback. They describe this machine. Browser and device latency are unknown. The right columns describe changes in displayed levels across 17 focus positions from 0.312 to 0.392. A lower step can mean a weaker lens. The second difference includes both intended motion and sampling artifacts.

| Lens | Median ms | p95 ms | Mean step | Edge second difference |
| --- | ---: | ---: | ---: | ---: |
| Off | 4.5 | 5.0 | 0.000 | 0.000 |
| Original 52 | 84.3 | 96.3 | 0.273 | 0.434 |
| Prototype 52 | 100.9 | 114.6 | 0.273 | 0.535 |
| A · Disc 32 | 55.2 | 64.0 | 0.406 | 0.519 |
| B · Bilateral 32 | 66.9 | 74.8 | 0.405 | 0.704 |
| C · Layers 32 | 51.3 | 55.5 | 0.475 | 0.635 |
| Disc 64 | 108.7 | 117.3 | 0.365 | 0.493 |
| Combined 52 | 125.8 | 142.0 | 0.375 | 0.672 |
| Combined 64 | 143.9 | 153.0 | 0.365 | 0.661 |
| Combined + filter 52 | 409.4 | 444.0 | 0.339 | 0.676 |
| Mixed 64 | 514.7 | 526.4 | 0.339 | 0.566 |

Across the 16 transitions, Combined 64 changed by 0.363 to 0.367 levels per step on average over the frame. The boundary second difference rose from 0.493 for Disc 64 to 0.661 for Combined 64. The improved stills carry some risk of shimmer along edges during a focus pull. Repeating the same focus and restoring the starting frame gave pixel-exact results for all 30 variants.

The original cache takes 19.70 MiB. The unfiltered lenses reuse it. Combined 64 reads the center, a nearest texel, 13 probes and 64 color samples. Picking a focus point adds one depth read per output pixel. Original 52 uses one center plus 52 color reads. Adding the filtered pyramid costs an estimated 52.53 MiB, one static decode and mip generation, plus two linear-texture lookups per tap. Its measured one-time setup here was 106.9 ms. Counts exclude driver padding, the original depth buffer, display target and measurement attachments.

All methods redraw the lens once per event. The cached terrain never needs regenerating during refocus. The 128-view initial reference took 90.28 s for its subviews including readback, outside setup and export. This is an offline check. [Raw timings](evidence/interaction.json) and [view records](evidence/references.json) include the individual samples.

## D2 · Build simplicity for AI agents

The [page builder](build.py) starts from the frozen study for every run. Off uses one guarded replacement and the existing prototype three. A, B and C use six study edits, including two new uniforms for pupil radius and the picked coordinate. These edits preserve the terrain and one-draw focus controls. The silhouette correction adds two small substitutions in the lens code. A filtered version adds a seventh study edit, an auxiliary sampler, a decode shader and texture lifetime management.

Counting nonblank active lines in the final lens fragment gives 28 for the original, 32 for the prototype, 57 for A, 58 for B, 71 for C, 85 for Combined and 93 for Combined + filter. This describes the code an agent must verify. It does not measure how long an agent takes. No additional engine API, geometry or dependency is needed to run a basic preview in WebGL 2.

## Review and recommendation

The [independent review](VERIFY.md#review-and-interpretation) confirmed both unfiltered Combined budgets improved boundary error over the same color count in all six views. Use **Combined 64** when the lip and sand texture are the priorities. Use **Combined 52** if fewer lookups matter, or the simpler disc when surfaces are continuous and the extra depth decisions are unnecessary. The filtered version is useful for point-like glints. Use true aperture views for critical silhouettes and hidden geometry.

The [tap test](evidence/picking.json) found 1,212 display centers where bilinear depth missed the visible surface by more than one depth step. Nearest selection reduced that count to zero, with at most 0.075 px equivalent radius error at R = 32. [Browser checks](evidence/browser.json) confirm real WebGL redraws and exact reset. These synthetic events cannot establish hardware responsiveness, photographic preference or performance on another scene.
