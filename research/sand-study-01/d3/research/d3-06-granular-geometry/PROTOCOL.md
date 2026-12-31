# D3-06 · Decision rules before capture

**Split.** Reproduce the untouched Study 01 and full shipped probe in the browser. Compare three alternatives separately against the untouched generator. Shape varies cap cuts at fixed footprints. Sort exchanges locations to correlate sizes with a broad field. Space tries better separated nearby sites. Keep original draws and all grain marks. No combination until individual evidence and review justify it. Restrict edits to this study. A separate technical note covers representation.

**Controls.** Use the same study.js, bed design, seed, material, sun, lens and 2048 × 1152 resolution within every image comparison. Keep a literal initial 5400 view. For a scale sweep use physical camera distances 1100, 5400, 10800, unchanged pitch and FOV, focus on the origin and compensate depth encoding for camera translation. Compare only the central 720 × 360 rectangle across methods per distance to exclude distant field boundaries. Confirm coverage. Render the published seed 83704216, then repeat across independent seeds 191713 and 426007 for robustness. Full seed changes also change the base noise. Work in matched pairs only. Check hashes of marks, final RNG, bed, centers and winning labels. A changed mark sequence invalidates a distribution comparison. Require reproducibility on repeat generation.

**D3 first.** Document size quantiles, aspect, axial orientation concentration and vertical proportions of attempts. Distinguish roundness, form and sphericity from proxies. Inspect cap sections, duplicate profiles, cell aliasing, exposed area, hidden attempts and disconnected or single-cell traces. Examine roughness of the relief after removing bed, adjacent and longer-lag increments, sun visibility and shadow texture. Measure nearest center distances relative to size, deep projected overlaps, and correlation of neighboring sizes plus coarse variation by area. Check for new short-period peaks or directional artifacts.

- Shape should diversify the normalized cap relative to identical cuts without losing over 10% of the original exposed count or introducing repeated spikes. Prefer smaller interventions when the original view cannot resolve the change.
- Sort should raise local size correlation by at least 0.02 in each seed while retaining the original size distribution. Check for artificial patches and changes to nearest distances.
- Space should cut the fraction of centers closer than half the sum of equivalent radii by at least 20% relative, without losing more than 10% of exposed grains or introducing visible rows. This tests a footprint proxy, never physical non-intersection.
- Flag central luma shifts over 5 display levels, final clipping increase over 0.1 percentage point, or RMS horizontal detail outside 80–120% of its paired control. Inspect matching native crops, ridge, shell, hollow and distant texture. Visible grid, distracting silhouette, lost shadows or new highlight artifacts can veto a numeric pass. No absolute realism claim without matched photographs.
- Test interactions using paired unchanged single-module edits on original and selected geometry. Report the change in the response to each edit, separate from main effects.

**D1 and D2.** Compare cold generation and stamp work, memory, scaling at fixed grid with fewer and more attempts, synchronized terrain and focus draws, sample count and variability. Count source changes, state added, resource bindings and integration risks. Favor simpler solutions on weak visual evidence. Treat scores as screening rules, not measured geological targets.

**Review.** Keep failed trials. Let independent inspection and a specific residual defect decide whether to refine, combine or stop. Inspect reference images where available and report unresolved questions.

## Iteration after inspecting the first published-seed frames

Shape preserved marks but cut the number of exposed grains by 5% and reduced relief SD from .901 to .818. In the close render, the soft crown tops still look similar. Try **mixed**, a separate population with varied cuts on two of every three qualifying grains in expectation, restricted to area-equivalent radius ≥ 2 cells. Keep small and some large grains rounded. Use a second stream for cuts so a possible future pairing with Space cannot directly reuse its candidate offsets. Goal is to recover exposure and preserve some irregular profiles. Multiple changes make this a design comparison, not attribution to one parameter.

Sort raised neighbor correlation to .081 but created a bright patch and shifted the near center by +5.765. Try **partial**, retaining the same sort decision on only 60% of eligible pairs in expectation. With two correlated neighbors the effect might scale approximately as .6 squared. Retain the original +.02 and 5-level guards. Do not seek a particular correlation by retuning against the three seeds.

## Combination and interactions

The independent reviewer identified a residual loss of hollow relief and extra single-cell traces. In the published seed, Mixed recovered exposed count (452,777) and reduced the close luma change to +2.21, with 87 distinct normalized profiles among 512 samples. Space reduced close neighbors by a third on all seeds. Only now test **combined**, applying the same Mixed stamp at the exact Space centers. Compare against both parents and the untouched bed. Check whether exposed-count gains translate into more than isolated single cells. Do not combine the sorting field with this test.

Use **Mixed alone** for interactions to retain identical grain positions. Measure the response with and without Beckmann 0.15 from D3-02, then independently with the unmodified D3-07, D3-09 and D3-05 probes at 1.0. Keep one effect per pair and the original focus, camera and seed. Look at mean and tail absolute channel differences of the two signed responses and changes to rim, hollow and shell. A response difference establishes sensitivity, without selecting another module.

## Reviewer challenge to Partial

Partial was intended to select 60% of pairs without changing the stock of grains. The reviewer found that its unsigned RNG state is exactly the last orientation draw. Test whether gating instead by the ordinal of the pair removes that dependence. Keep the old result, threshold and field for a matched comparison. For second members of swapped pairs count the fraction with angle below 0.6π, expected near 60% under orientation-independent selection. Call this variant Indexed. Inspect the same views, seeds, correlation and guards. Stop after this check even if the correlation or contrast goal fails.

## Final check on exposed grains

Independent review noted that two winning vertices can be disconnected. Before relying on the exposure gain, count grains with at least two winning vertices **all connected to each other** by paths along edges of the actual Study 01 triangles through vertices won by that grain. Report the fragmented remainder separately. Compare all methods on all three seeds and check each ownership digest against the first audit. If Space loses its advantage over the original on any seed, withdraw the claim of consistently improved exposed detail. A connected patch can still be invisible from the camera.
