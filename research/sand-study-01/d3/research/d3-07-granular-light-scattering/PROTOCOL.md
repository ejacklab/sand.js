# D3-07 decision rules before running

Question from the SRR brief: can low sun reach shadowed grains without spilling through a ridge? Keep clear air, the original dry material and original lens. Measure the source before compositing and judge the final frame separately.

1. Freeze Study 01 and full D3-07 through browser SRR. Compare off, probe, attenuation inside one grain, single diffuse exchange and multiple exchanges independently. Use the same recorded draws, seed 83704216, geometry, materials, baked visibility, lighting and output 2048 × 1152 per comparison. Use full and half strength, original framing plus the Module 06 center-focused distances 1100, 5400 and 10800. Read center 720 × 360, original rim and hollow, and inspect native grain crops. Compare within a view only.
2. Prioritize D3. Require finite nonnegative transport with no net gain per linear channel in controlled equal-area tests. A black receiver behind a solid barrier must have no direct shortcut above 1e-6. Test across a label boundary, in reverse light and at increasing path lengths. Compare indirect light with a diffuse reference including a brightness control. Treat a near-zero response as inconclusive even if it avoids leakage. Inside-grain and external transport answer different questions.
3. Screen for smoothing and glow. Flag over 5 display codes of mean center shift, a loss over 10% in horizontal RMS detail or rim minus hollow contrast, or over 0.1 percentage point new clipping. Compare paired change with a uniform brightness shift. Inspect localized response even below these thresholds. The flags are practical safeguards, with no claim of perceptual calibration.
4. D1 records cold generation and transport time, peak process memory, texture bytes, synchronized draws and sensitivity to placement count at fixed grid. D2 compares source dependencies, state and bindings. Prefer simpler solutions when evidence is weak.
5. Separate material sensitivity from the original image ranking. After the first results, refine the best supported mechanism against its observed defect and check interactions one at a time at fixed settings. Preserve all failures. Ask an independent reviewer to inspect images and numerical claims. Do not infer full energy conservation or geological accuracy from a local budget.

## Second wave after the sparse runs

The blocked axial test passed for Bounce but the diagonal saddle still received 0.03462 red through a triangle edge. Open receiver luminance in the independent diffuse scene was only .00332 against .00963. Try all offsets through √10 cells with visibility checked at every crossed triangle edge. Require the shortcut to vanish, lower raw error, preserved global channel bounds and report the mean-matched error even if worse. Check the lighting interactions with this single-bounce variant if it passes the blocker. Retain the same material parameters.

## Transmission follow-up

Inside changes crown edges but contributes nothing to the two-grain receiver. Isolate a single backlit cap with a hard mask. Count how far light reaches into the other half, test wider and flatter caps with the same center, and reverse the light. Compare materials at constant incident field. Do not use this diagnostic to calibrate coefficients.
