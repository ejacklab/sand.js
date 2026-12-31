# Independent review

I checked the controls and A/B/C SRR packets against [the protocol](PROTOCOL.md), inspected the shader edits and recalculated luma from the captured PNGs. These verdicts separate the transport questions from the decision to enable dust.

## First wave

- **Clear control PASS.** The pinned image rendered with rim minus hollow luma 83.47 and rim horizontal RMS 13.10. The corresponding 90% floors are 75.12 and 11.79.
- **Original probe FAIL for full-strength texture preservation.** Warm haze is visible but weakens the hollow. Its luma standard deviation falls from 8.47 to 5.14. Even the best isolated variant by that measure, B at 5.45, loses substantial variation. A grain test restricted to the bright rim misses this regression.
- **A PASS for optical depth, FAIL for a visible advantage.** Density integrates to 40 below zero plus 25 above. The exact transmission is exp(−0.0011 × 65 / 0.4). A recovers it on the test ray. Its rendered hollow is visually indistinguishable from the probe at this zoom.
- **B PASS for the discrete ridge.** I enumerated the 241 × 8 midpoints using the first ridge vertex at index 250. The blocked condition is y + (250 − x) × 1.13 × 0.29 < 20. Only 32 of 438 blocked points see a blocking tap among the three rounded offsets. The horizon propagates that first vertex to every receiver and eliminates all 406 misses here. The reference shares the diagonal lattice and soft visibility rule. This cannot prove accuracy between vertices.
- **C PASS for the lit ray.** Independent adaptive quadrature at x = 0 gives 0.01529622 per unit incident radiance, including the floor's two-unit visibility transition. I integrated phase × density × k / 0.4 × visibility × exp(−k D(y) (1/0.4 + 1/L.y)) from −40 to 50, splitting at −38 and 0. Eight steps give 0.01816105 for the probe and 0.01536538 for C. C still misses the same ridge samples.

**All four full-strength first-wave dust renders FAIL contrast.** Relative to clear, the probe, A, B and C retain 87.57%, 87.57%, 88.49% and 88.74%. All pass the rim grain and clipping limits. The maximum channel value is 251.

I compared native-scale crops starting at (420,235), (1750,105) and (555,916) with sizes 400 × 180, 152 × 180 and 152 × 180 respectively. The pale distant shell remains distinct. The soft foreground stays blurred. The first-wave dusty frames change those control crops by about 1.58–1.59 and 1.30–1.32 RGB levels on average against clear. I see no obvious broad bands or bright silhouette halo in those cuts. **BLOCKED for realistic visible shafts.** The warm veil is easier to identify than a separate beam. A profile residual is a sampling diagnostic and cannot establish perceptual banding in this textured frame.

## Follow-up

I checked the nine-frame SRR packet ending in `32f19b7439de9ab7`, repeated the crop inspection at the same scale and recalculated all four follow-up contrasts.

- **B16 PASS for sampling, FAIL for contrast.** The maximum adjacent error jump on the synthetic profile falls from 0.000309 to 0.000117. The capture retains 88.71% contrast. Doubling the steps does little for lit-ray accuracy.
- **BC16 PASS for combined transport, FAIL for full-strength contrast.** Profile scatter MAE falls from B16's 0.001624 to 0.000123. The frame retains 89.68% contrast, below the original floor even though it is close. The same brown fill is visible at the bottom of the hollow.
- **Both quarter-strength trials PASS the image guardrails.** The probe and BC16 retain 96.16% and 96.66% contrast, respectively, and each retains over 99.5% rim RMS without clipping. Hollow standard deviation recovers to 7.19 and 7.36. The shell and foreground stay stable. BC16 changes these crops by only 0.41 and 0.34 levels against clear.
- **BLOCKED for a perceptual preference between the lighter versions.** They differ by 0.062699 RGB levels on average across the whole frame. I cannot reliably distinguish them at native size. The stronger case for BC16 is its response to narrow blockers in the controlled model. Keep clear air for this scene. Reconsider the cost of the horizon only where airborne dust and intervening occluders are supported by a reference.

Single software captures cannot isolate GPU cost, shimmer or motion stability. A separate moving, calibrated dusty reference is still missing.
