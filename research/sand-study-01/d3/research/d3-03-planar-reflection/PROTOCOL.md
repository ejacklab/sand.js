# D3-03 · Plan before capture

One question drives this study. Can a shallow pool reflect the bank at the right position and strength while the viewer still sees submerged sand and a continuous wet edge? Keep the dry reference untouched. Change no shared modules. No other D3 technique is selected.

## Split

- COO2 investigates published observations. A terrain implementer reproduces Study 01's two camera passes. The lead implements and measures water, checks the evidence and makes the recommendation. A separate reviewer challenges the resulting frames and metrics.
- Freeze dev 417d63fb5a3ba944570e16b5edd9158598de777d. Use study.js and embedded HTML hashes from experiment.py, Three r188 conventions, seed 83704216, unmodified terrain synthesis including its .40 pitch, fixed lighting, focus .352, 3031 × 1704 target, 2048 × 1152 output. Change only the viewing camera and matching focus transform between sets. Start with pitch .40, then .25 and .65 (pitch is sine of elevation). Hold pool y = −55, x = −700…−100 and z = −620…−180. Check for truncation. The existing probe uses a flat dark bed and Schlick response. Use amount 1 for its on reference and 0 for its own off control.
- Also measure a shared wet control with depth-dependent visible bed and damp margin, zero reflected weight. A uses distant uniform sky. B uses a clipped half-size mirror. C filters the same projected radiance for unresolved roughness, initially Gaussian sigma 3 mirror texels. Use exact air/water dielectric Fresnel for A–C. Keep wet substrate identical. Treat a full-size mirror as a sampling reference only. Isolate filtering by comparing to the corresponding filtered full-size image as well as the smooth reference.
- Full-size and half-size refer to the supersampled target. Chrome launch is unavailable here. Check equivalence of the offscreen shader replay against the published dry PNG before interpreting changes. Keep judgments within matched sets.

## Run and review

D3 comes first. Measure errors in encoded RGB levels (0–255) and report support sizes. Avoid diluting a small puddle with background.

1. Verify bank alignment independently by tracing reflected rays against the seeded height grid. Compare full-size hit/miss and projected mirror samples. Investigate disagreement over 2% and displacement above one output pixel. A sky-only approximation cannot establish local correspondence. Report errors within the water and near the bank separately.
2. Check Fresnel at normal, grazing and intermediate incidence against the two polarization coefficients. Require monotone grazing increase, normal near 2% (±0.1 percentage point), grazing limit 100%. Report actual range over visible water. Compare roughness with the same camera and mask. Look for loss of reflected structure, edge leakage, stripes, clipping and blur. Measure high frequency as mean absolute adjacent radiance changes, only within water.
3. Compare the first 3 target pixels of water with adjacent exposed grains and deeper interior. Report shoreline contrast, shallow texture variation, visible coverage and bright clipping. Changes outside the wet control's water mask before focus, or beyond focus support afterwards, are regressions. Inspect equal-scale crops. A small difference or smoother signal alone does not prove realism.
4. D1 records submitted triangles, target sizes and synchronized elapsed times (warm-up then at least five repeats, median and nearest-rank p95). Separate CPU composition, terrain and post. Treat these as descriptive software costs. D2 counts incremental inputs, extra draws and implementation lines and checks repeatability. These are proxies for agent effort.
5. If filtering erases structure or samples invalid surroundings, test a narrower or spatially limited filter. If the pool clips or the shore leaks, isolate and repair that first. Retain failures. Prefer the simplest candidate that preserves the required bank and material cues. No production decision follows from synthetic evidence alone.

## Decision after first renders

The 0.25 view has just 1,685 water samples. All see a bank at full size, but 40 nearest half-size samples see sky. Even narrowing sigma from 3 to 1 left a 5.32 level display error versus a smooth mirror. Test whether excluding taps outside visible water reduces that halo. Use the same sigma 1 and renormalize over eligible texel centers. Retain a smooth fallback when no tap survives. Require improvement against narrow at 0.25 and check for new errors at .40 and .65. This estimates visibility, not a physical rough surface. Also test a full-sized projection restricted to a guarded pool rectangle if full-size storage makes accurate contacts impractical.

## Independent review follow-up

The reviewer identified two simultaneous changes in the filter. The guarded method both centers taps and rejects ineligible samples. Keep the centered taps and remove only rejection. Compare the same displayed water masks against the smooth reference at all three angles before assigning a cause. Limit the claim to the measured views.
