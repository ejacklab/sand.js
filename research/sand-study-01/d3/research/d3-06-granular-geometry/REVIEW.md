# Independent review of D3-06

I checked the browser controls and the initial, refinement and surface-audit packets against the [decision rules](PROTOCOL.md). I inspected matched crops on seed 83704216, including the raised rim and hollow at (495,240), the pale chip at (1244,533) and the center at all three distances. To check the measurements independently I decoded native PNGs, cropped x 664–1384 and y 396–756 (exclusive ends), projected RGB onto (0.2126, 0.7152, 0.0722), then took paired mean differences and ratios of horizontal first-difference norms.

## Single changes

- **Control PASS. Shipped probe FAIL for profile variety.** The original and fixed cuts each produce one normalized profile. The probe flattens the top of the pale shell. Its near center gains 3.615 display levels while retaining 94.12% horizontal detail on the published seed. Neither proves a more natural surface.
- **Shape PASS for diversity, weak visual evidence.** The 512 different profiles pass the narrow test. The near highlights still look soft and similarly flattened. Exposed count falls from 450,649 to 428,167. Subtracting singleton winners from both leaves a loss of 16,118 grains with at least two winning cells. This loss recurs across seeds. The shell retains its rounded edge.
- **Sort PASS for correlation, FAIL for the near view.** The published seed gains 0.077612 in nearest-neighbor size correlation. The near center gains 5.765 levels, exceeding the five-level flag. A pale patch of fine grains stands out between coarser patches at intermediate distance. The other two near shifts are smaller, 3.681 and 1.471. The patch is evidence of a risk, not a general law of sorted beds.
- **Space PASS for separation.** The close fraction drops from 0.701326 to 0.465687 on the first seed. All twelve center shifts are within one level. No obvious rows appear in the inspected views. There is a small spacing signature in the counts at lag three and the singleton share of exposed grains rises from 28.55% to 30.18%. Gains persist after excluding singletons, with 26,944–27,757 additional multi-cell winners across seeds. A multi-cell winner can still be disconnected.

## Refinements

**Mixed PASS for reducing the loss of relief.** Large grains retain a mix of round and flattened crowns. In the published near crop luma gains 2.213 levels against 3.627 for Shape. The exposure gain over original is entirely accounted for by singletons. Multi-cell winners actually drop by 157–210 across seeds. Prefer Mixed over universal cuts for a stationary comparison at fixed locations. It cannot repair the seven missed isolated caps or recover undercuts identified by the [resolution test](LOD.md).

**Partial FAIL for isolation of the selection rule.** It passes the correlation and luma screens. But in the [study](../../../study.js) the last draw before each call is the angle. The unsigned state saved as `secondSeed` is that draw times 2³². Gating swaps below 2,576,980,378 therefore admits second stamps with angles below about 108° and excludes the rest. Equal global mark hashes cannot detect this link between orientation and eligibility. A gate independent of mark attributes is necessary to interpret this as a test of weaker sorting alone.

The [angle counts](evidence/selection.json) confirm the diagnosis. All 148,748 swaps in the published Partial case involve a second stamp below the angle cutoff. Indexed chooses by pair ordinal instead. Of its 148,653 swaps, only 89,104 (59.94%) fall below the cutoff, close to 60.07% for unrestricted Sort. **PASS for removing this specific coupling.** A deterministic schedule still deserves a check for spatial artifacts.

**Indexed PASS for moderate sorting.** The corrected three-seed audit gives paired neighbor correlation increases of 0.027648, 0.025753 and 0.029261 in protocol seed order. I measured center luma shifts from −0.031 to +2.805 across the twelve views, with horizontal detail at 96.12–102.84% of original. The fine patch is less conspicuous than with full Sort. I see no obvious repeated rows in the matched crops. This tests controlled clustering without establishing the appropriate strength for a specific beach.

## Combination and resolution

**Combined PASS for retaining separation, no demonstrated advantage over Space in exposure.** Checking the main packet across all three seeds, I measured center luma increases of 1.176–2.517 and horizontal detail ratios of 96.49–98.49% against the paired original. Combined keeps the Space centers and adds 26,118–27,036 multi-cell winners over the original. Space alone gives 721–826 more such winners than Combined. In the near view, moving the large bright grains is more conspicuous than changing their cuts.

**Local resampling FAIL for a seamless switch.** On the local plate the pair of pale grains in the enlarged inset separates more clearly at 4× with new cap samples. Their smooth inflated tops also become more obvious. The 2× Mixed patch flattens one crown, but its horizontal detail ratio against native Mixed is about 7.83/5.89 = 1.33, above the 1.20 screen. Side-profile error on an isolated cap and brightness continuity under low sun give different decisions here. Keep the resolution result as a diagnostic. Movement and seam continuity remain untested.

## Interactions at fixed centers

**PASS for isolating the four responses.** I recomputed the absolute difference between (Mixed with effect − Mixed) and (original with effect − original) from the ten matched frames. The pale shell retains its outline in all four pairs. The rim and hollow respond differently.

- **Scattering** has the widest large changes, with 23,089 pixels above eight in at least one channel. Mean absolute response difference reaches 1.18 levels on the rim and zero in the hollow.
- **Beckmann** has 1,255 such pixels, with mean response difference 0.043 on the rim and zero in the hollow.
- **Occlusion** changes the response throughout the inspected regions, but the largest absolute channel difference is four.
- **Focus** has only 782 pixels over eight, yet the upper-left ridge shows a jagged edge in both focus variants. At (135,70) from the upper left the red level goes from 145 to 210 on original geometry and from 137 to 32 on Mixed. The difference between these responses is 170. A whole-frame mean of 0.025 hides that sensitivity. **FAIL for treating focus as insensitive to cap changes.** This example cannot attribute the edge artifact to geometry alone.

## Recommendation

Keep the original as the control. For fixed grain positions, Mixed limits the loss of relief. For crowded placements, Space alone gives the clearest measured benefit. Reserve Indexed for scenes with evidence of local sorting. **BLOCKED for photographic superiority.** Different magnification, illumination and camera angles prevent a direct realism ranking against the sieved samples.
