# Decisions before ranking

The question is whether angular visibility grows softer with distance while grain contacts remain dark. In the supplied edge pilot the largest lower step moves. Check the actual slopes on a known edge before interpreting a display maximum. Preserve every result, including failed controls.

## Controls and units

Use dev 046a36da25165ac916c53492e61bb5501ed7dffc. Keep the unmodified Study 01 and the shared full-strength probe. No change to the other eleven modules. Seed 83704216, 2304 × 2560 vertices, spacing 1.13, original .40 pitch, distance 5400, original minerals, AO, authored gains, light color and direction, exposure, tone curve, 2048 × 1152 display and focus .352 with 52 taps. Only the shadow scan may change. Test amount zero as a direct function call since shared plan validation excludes zero. Use a separate plan for each requested strength.

Repeat the two pilot pages in Chrome. Require exact published baseline RGB, the given changes rounded at the pilot precision, and agreement with the native replay on those controls. Inspect both strip profiles and their first differences. Use a pinhole resolve with the same display transform on the same cache to isolate focus filtering. Recheck vertex input identity, depth and actual shadow output separately. Measure geometric visibility before gain, albedo and postprocessing.

## Selection

- A. A directional adaptation of PCSS with an orthographic map, blocker-depth search, then variable-radius depth comparisons. Test discretization on grain contacts.
- B. A single scan carrying the height and distance of the winning blocker and a circular segment integral. It exploits the exact Study diagonal. Test missed azimuths and changes of blocker.
- C. Integrate area across several azimuths, using independent horizon heights along each slice of the source. Test whether this recovers thin and oblique shadows. Keep an independent disk-ray calculation separate.
- A hard central ray is the zero-extent control. Compare the shipped seven-elevation weights against more samples over their own interval to separate convergence from accuracy. Use the angular radius of the sun at one astronomical unit for the new algorithms. A larger source is a sensitivity check only.

## Geometry tests

Sample a flat bed, isolated grain, cluster, ridge and hollow and the real surface with independent area rays. Test a sun-facing straight wall on level and sloped receivers, varied blocker heights, two wall orientations, several distances and light elevations. Use direct visible fraction, 0 fully blocked and 1 fully visible. For subcell transitions sweep the wall height around tangency at fixed receiver distance. Compare 10–90 width in height and its equivalent spatial width against the uniform disk. Also measure actual spatial profiles at fixed height with interpolation, identifying under-resolved cases. Count reversals. Report both the variation of the 50% crossing and the width. The numerical reference must converge before interpreting small differences.

Require flat clear to 1/255 away from intentional border behavior and an opaque central barrier to cast shadow. Target median relative width error ≤10%, no reversal larger than .05 on the analytic wall tests and monotone widening at fixed orientation, slope and elevation. A tenth is small relative to doubling separation. At real vertices require mean absolute visibility error ≤.02, and ≤.08 on deliberately selected boundary samples to distinguish a good solver from a hard mask. Require fewer than 2% of strictly dark reference points (<.01) above .1 visibility and the reciprocal check for clear (> .99) points below .9. These tolerances are engineering screens, not psychophysical thresholds. Compare lower and higher reference counts and report sample sensitivity. An unresolved or missing threshold crossing is a failure, never a zero width.

## Picture tests

Use display luma Y = .2126R + .7152G + .0722B. Mean absolute RGB difference averages all channels and pixels. Local texture D averages horizontal and vertical mean absolute adjacent Y differences. Upper and lower metrics take the maximum absolute step of ten-pixel strip means. Half-open rectangles from the upper left follow the pilot.

| Region | x | y |
| --- | --- | --- |
| Hollow | 515–770 | 350–400 |
| Rim | 515–770 | 245–285 |
| Interior texture | 500–700 | 345–405 |
| Lit texture and mean red minus blue | 1300–1600 | 250–400 |
| Sharp lip | 335–440 | 391–416 |
| Defocused near grains | 900–1200 | 940–1090 |
| Upper strips in x | 440–560 | 128–192 |
| Lower strips in y | 825–865 | 690–760 |

For a direct look replacement require hollow within 2 luma levels, rim-minus-hollow within 10%, field warmth within 5 RGB levels, each texture within 10% of the matching control. Compare sharp and focused separately. The limits tolerate modest local changes but reject a broad regrade or obvious texture loss. Look for detached shadows, halos, texture popping or aliasing in paired native crops and maps. Do not optimize the two pilot strips. Preserve separate geometric and artistic verdicts.

## Cost and verification

Measure CPU generation and the shadow loop, synchronized terrain and focus draws separately. Benchmark the exact kernels over central crops at fixed spacing. Count samples, buffers, edited anchors and API changes. Prefer a simpler method when quality differences lie near numerical uncertainty. Refine only a measured failure. A stable one-time map can be reused by the original focus path. No extrapolation to mobile hardware.

A changed input, stale file, divergent observation, duplicate checkpoint or mismatched method set must block publication. Recheck after rendering, when measuring, before drawing comparisons and when constructing the final tables. An independent reviewer receives the actual evidence before the lead selects the recommendation.
