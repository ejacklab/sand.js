# D3-05 · Decision rules before rendering

**Problem.** In Study 01 some depth changes may smear across a focused bank. Rejecting every different depth may instead leave a hard, unphysical foreground silhouette. A useful change should preserve focused grain contrast, spread a defocused foreground and keep the existing interactive single-draw focus path. No change to the dry source or other modules.

## Split

The literature researcher investigates optics. A separate implementer constructs an off-axis aperture reference. The lead builds isolated post-processors, runs the comparisons and records the decision. An independent reviewer will inspect the frames and challenge a conclusion. SRR checks immutable inputs and outputs. Only D3-05 is selected.

Use dev 5ec95354beaaf555a6479d30abb848071c5f56a4, the verified Study 01 template, seed 83704216, camera pitch .40, light, geometry, 3031 × 1704 cache and 2048 × 1152 output. Preserve the original focus scale and 52-tap lens as controls. Include a pinhole output with no blur and the unmodified D3-05 prototype at amount 1. Study the current and prior work before choosing additional tests.

## Run

Compare at top-down rows .18, .352 and .75. Use pupil radii 12 and 32 scene units. The original and prototype have no physical radius control. Render their native strengths once per row, also compare weaker curves at 12/32 strength, labeled as adaptations. The initial three methods share an axial thin-lens radius, a round pupil, one cache and a 32-tap budget. A gathers a disc. B attenuates cross-depth taps. C separates foreground coverage from the far layer using source radii. Build each directly from the original. No effect stacking.

Use a separate mesh render through a 32-position pupil at .352 for both strengths, and .18 and .75 for 32. Reference rays meet on the axial plane F = 5400 − cos(pitch angle) × z, where z is the original ground-plane intersection. Also test analytic point and two-plane edges, an individual-grain close-up and a landscape-scale limit. No implied physical scale for the original scene.

## Review

1. **D3 first.** Compare display RGB absolute error (0–255), water-free native crops, high-frequency detail and extreme error against finite-aperture views. Inspect glints and the bright rim. For focused pixels (ideal radius ≤0.5 px), keep mean adjacent luminance variation within 10% of pinhole. Split near and far errors where ideal radius exceeds 2 px. Measure boundary errors separately. Never rank by whole-frame averages alone.
2. Check focus zero, signs and aperture scaling against lens geometry. Require focal placement within one 8-bit depth step on a plane. Compare a point's energy, radius and circular symmetry to an ideal disk. Measure variation within the disk. Check halos, ghost edges, near silhouette spread and far leakage against a two-layer analytic aperture integral. Treat zero-width foreground blur or leakage onto a focused surface as defects. Record where cached visibility is insufficient.
3. Sweep focus across at least 17 steps, check continuity, repeated endpoint and restored-frame identity. Compare adjacent frame differences, inspect for abrupt changes. A single lens draw must respond to pointer, arrow, double-click and R without terrain generation. Report tests and environmental gaps. Investigate depth haze by matched synthetic attenuation, actual grain relief and bright highlights without loading other effects.
4. **D1.** Compare post draws on one renderer with warm-up and at least five synchronized samples. Report median and nearest-rank p95, target storage, texture reads, and reference cost separately. **D2.** Count changed anchors, shader logic, extra uniforms and render passes. Use actual build and control tests. No claim about agent productivity.
5. If an approach fails an edge or detail check, use the measured failure to choose one improvement. Test a sample-count change only if point noise warrants it. Keep negative results. Prefer simple approaches for equivalent evidence. Disable the effect when the intended blur is subpixel throughout, when the target is diagnostic, or if a defect undermines the photographic goal.

## First decision after the point and edge charts

The strong prototype suppressed the far leak but produced no near spread. The two-layer method spread 0.098 of white into the first 20 background pixels on average (ideal 0.102). However, 78.6% of its interior point samples were empty and it returned only 44% of point energy. Test 64 reads on the same algorithm. Independently test decoding before interpolation, then footprint-filtered reads from the decoded pyramid. Preserve the original cache and compare any benefit against the added setup, memory and possible depth bleed. Measure convergence at the initial focus because the two halves of the 32-view aperture reference disagree by 4.65 display levels on average.

The pyramid removed empty samples but raised the focused-side leakage to 1.27% of white (32 primary depth reads). Test a guard that falls back to unfiltered decoded color when mean depth and local depth diverge. Seek below 0.5% on the synthetic edge without reintroducing empty point interiors. Compare against the same unguarded footprint.

## Fixed measurement regions

Before scoring candidates, classify real discontinuities by a 3 × 3 target-depth span over 40 scene units (between the measured 99th and 99.9th percentiles). Dilate three display pixels on either side for a boundary band. Classify highlight pixels by the brightest 1% of pinhole luma and keep the D3-02 sample at (1557,384). Measure focus retention with horizontal and vertical differences inside the focus mask. Compare the original view against both 32 and 128 subviews. Use the exact original focus pass in the main controls. Exclude the outer 20 pixels from lens-error comparisons because the single-view image clamps samples there. Record edge-of-screen error separately.

## Decision after comparing actual sand

At row .75, R32, the boundary MAE against 32 subviews was 5.61 for A but 24.36 for B and 15.68 for guarded C at 64. Both can reject samples along a far wall even when both surfaces should blur. Test C with the same guard and only change the background rejection weight to fade away when the source is itself behind focus by more than 1.5 pixels of blur. Also compare A at 52 and 64 reads to control for compute. Keep the first runs even if the more elaborate method loses.

## Close-up and touch checks

The reviewer identified that bilinear focus picking can select empty space between surfaces. Compare both depth choices at every display center against the corresponding nearest visible terrain sample, then use nearest depth for taps. Leave the sampling of blur color continuous. For the grain centered near (1557,384) in D3-02, also project a five-times tighter field of view with the same optical center and compare the 52-read disc against pinhole and a 32-view finite aperture. This is a separate fixed-camera comparison. Check central detail, peripheral blur, precision and the visibility of the heightfield triangles.

The selective change improved the .75 boundary, but chart leakage rose to 3.84% at 64 depth reads. A partially mixed bilinear depth can falsely imply that every contributing sample is behind the plane. Check the closest depth of the four source texels only for ambiguous taps, leaving the rest of the filter unchanged. Require ≤0.5% leakage and check the 17,265 real boundary pixels again.

## Independent challenge after the first review

The reviewer moved a vertical white edge to cache x = 1515 at the true 3031 × 1704 resolution. Mean loss in six focused columns was 13.84% with Closest 64 and 7.61% without DOF. The two surfaces can mix in the central depth before any tap rejection. Test 33 edge positions, including this one, against the pinhole through the identical resampler. The black background is constant and the white object is focused. The aperture should therefore leave the image unchanged. Compare 12-column mean absolute error, both sides, mean and worst edge. Keep the aligned chart and actual sand as controls. Test a small revision to C that retains the focused color when the nearest visible texel is in focus but the interpolated center is much farther away. Accept it only if it reduces the phase error, keeps the original chart targets and avoids a real boundary regression over 0.1 display level in any referenced view.

The first browser trial exposed two texture options missing from the frozen Three.js export list. Check the half-float pyramid settings against the pinned constants. Verify WebGL 2 in Chrome on copies of the generated pages using actual pointer and keyboard events, zero graphics errors, exact resets and one sample every six pixels against the native draw. The first same-row tap pair happened to address equal depth codes. Use (0.25, 0.40) and (0.30, 0.40) on opposite sides of the bank so a two-dimensional selector has a measurable effect.

## Reference sensitivity and final comparison

The 32 subviews for .180 and .750 at radius 32 had disjoint-half differences of 5.30 and 5.04 RGB levels. At .180 the original beat both disc budgets at the boundary despite larger errors overall. Complete the 32 and 128 subview matrix at all three rows and both radii before deciding whether this reversal holds. Preserve the initial estimates and separate reference sensitivity from method error.

## Optical limitation in the grain close-up

At the illustrative 1.007× magnification and f/32, a symmetric lens has working f-number about 64.2. At 550 nm the first-zero diameter of an Airy pattern is about 4.90 output pixels. A purely geometric reference could overstate focused detail. Quantify sensitivity on the same 72 × 72 central patch by applying an energy-normalized, wavelength-specific diffraction kernel to the 32-view linear render before the display transform. Keep a geometric control, compare two truncation widths and verify the input hashes. This local sensitivity check cannot stand in for wave propagation at every depth. Do not add diffraction to the main candidates.

## Follow-up on the remaining disc failure

At .180 and radius 32, the 128-view estimate confirmed the boundary reversal. The original scored 4.226 against 5.717 for Disc 64. At (506,426) the behind-lip radius was +1.8 px and the front reached +3.5 px three rows down. The reference RGB mean was 137 and A returned 59. At (50,36) the corresponding radii were −3.0 and −1.9. The reference was 29 and A returned 99. A receiver can use too small a disc in front of focus and too large a disc behind.

Compare a follow-up to A at 64 raw reads. Spend twelve on estimating the nearest signed radius, then 52 on the original color disc. The target is to reduce error in the .180 wide-pupil boundary band and improve both near spread and the leakage test. Measure every other real band, point energy and transition noise. Avoid favoring a revision that simply leaves an unnaturally sharp strip of background. Keep the simpler disc if the new estimator trades defects without a clear benefit.

The 12-probe disc reduced .180 boundary error from 5.717 to 3.148 and returned 0.0985 near spread, but it still returned only 45% of point energy. A focused occluder can shrink the receiver disc all the way to zero. Test a background whose radiance varies sinusoidally with row (period six pixels, mean 0.5, amplitude 0.4) behind a sharp white foreground. Its horizontal invariance makes the aperture average independent of distance from the lip. Measure error against the circular integral and compare against unobstructed background. Try retaining the receiver radius and rejecting sharp foreground taps only where the closest radius approaches zero if the first version leaves a sharp stripe. Compare at the same 12 + 52 lookups. Use 64 color taps only to separate integration error from the 12-probe cost.

The narrow strip was real. Mean error of the 12-probe version against the sinusoid was 0.298 near the edge versus 0.008 in the unobstructed region. Try the masked version. Isolated point energy is still 0.451. Transfer C's guarded pyramid to this radius estimator as a separate follow-up and remeasure energy, spill and performance. Keep the unfiltered version for comparison.

## A partially defocused occluder

The reviewer pointed out that a lip at axial depth 5400 in the .352 wide configuration blurs by only 2.315 px, even though the search extends 11.223 px. The far wall blurs by 5.148 px. We moved the white foreground of the striped test to that depth. At distances 3.5 to 8.5 px into the exposed background, the correct aperture response is unaffected by the lip. Masked 52 gave 0.1363 error versus 0.0083 well away. Probe once more toward the selected surface at its own projected radius. If it cannot reach, retain the background radius and reject closer taps. Require error below 0.02 on both stripe tests, near spread within 0.01 of the ideal, and lower real boundary error than the uncorrected equal-color-budget disc for the main recommendation. Include the extra read in cost. Keep prior results for comparison.

## Final combination after repeating the edge-position challenge

Bounded 64 reduced the partly blurred lip error to 0.009, but had a 15.11% white-side loss at the shifted edge that defeated C. In a direct pilot, applying the same center correction as Mixed reduced it to the 7.61% pinhole response. Across each actual view this changed 0–45 pixels at 64 color taps. Test this combination with both color budgets and the filtered version. Require lower mean shifted-edge error, less than 0.1 level of boundary regression, and the same two striped and silhouette tests as Bounded. If this holds, end the iteration. The cache still cannot show genuinely hidden sand.
