# How much light crosses a grain boundary?

## Protocol before transport

Compare inter-grain transport separately from camera, sky, glints and tone mapping. Use the same synthetic 21 × 21 heightfield of two adjacent, differently tinted grain caps. Fix direct illumination to the left cap with a masked overhead source. Keep the right cap entirely in shadow. Repeat with an unlit ridge between the two. Use the original diffuse source term as a boundary condition and the dry bounce reflectance for the diffuse reference. Measure only the shadowed receiving cap in linear RGB.

Compare disabled, the full four-tap fill, Inside, Bounce and Walk at full strength. Test the algorithms against an independent, all-pairs diffuse radiosity solution, including visibility. Require reciprocal exchange and a converged solution with no generated energy. Use the single reflected bounce as a cross-check against the converged result. Report raw per-channel mean absolute errors and errors after multiplying by one scalar to match mean receiver luminance in the open case. Apply the same gain to the blocked case. A zero signal stays zero. An improvement in mean alone is insufficient. Check whether spatial and color errors survive mean matching and whether a blocker extinguishes transport. Retain misses and leaks. A diffuse surface reference cannot arbitrate scattering inside grains.

## Which model is the reference?

[reference.py](reference.py) solves diffuse interreflection following [Goral et al., 1984](https://doi.org/10.1145/800031.808601). This is a small, discrete model with a specified boundary source. It has no measured mineral constants or photographic calibration.

- In grid coordinates the grain centers are (7,10) and (13,10), radii (2.6,3.4). Height is the Study 01 dome with vertical radius 2.6, offset −0.32 and no jitter above a zero bed. Grid spacing is 1.13. The blocker raises column 10 to 3.5. Direct visibility stays fixed to isolate the indirect path. The ridge also changes the centered normals beside it. The overhead mask is a controlled input rather than a simulated cast shadow.
- Native tint bytes are (165,210,255,97) on the warm source grain, (135,80,255,0) on the cooler receiver and (70,128,255,0) elsewhere. The source S uses the study's diffuse response with normal illumination cosine, direction (0,1,0) and artistic sun RGB (2.22,0.70,0.233). Dry diffuse reflectance ρ = 0.85 min(1, base/2) is applied per channel at each reflection.
- Join all pairs of the 441 surface nodes, including same-label paths. Weight node j at i by Fᵢⱼ = Vᵢⱼ Aⱼ cos⁺θᵢ cos⁺θⱼ / (π r²). Use patch area A = step² / N.y with the centered unit normal N. Test visibility at every crossing of integer x, z or x+z. Those lines partition the study mesh into triangles, so clearance is linear between crossings. Penetration over 10⁻⁷ blocks a path. Grazing equality is allowed. This is differential patch quadrature with reciprocal exchange. Finite patch extents and subcell occlusion remain unresolved.
- Check Aᵢ Fᵢⱼ = Aⱼ Fⱼᵢ. Maximum row sums are 0.143 open and 0.182 blocked. Neither scene requires normalization. Since ρ < 1 and rows leave energy available to escape, reflected power contracts after each application. Sum successive terms of B = S + ρ F B until the last added term peaks below 10⁻¹² (10 and 9 iterations). Only B − S on the 31 shadowed receiver nodes enters the comparison.
- [transport.js](transport.js) runs directly in Node. The four-tap [shipped shader](../../modules/d3_07_granular_scattering.py) is evaluated at grid vertices in NumPy. S is zero at the receiver, so the direct debit there vanishes. Candidate Walk can still spend part of its received light. The radiosity target measures outgoing diffuse radiance with the incident field held fixed. It does not subtract that artistic debit.

## Decision after the first comparison

The sparse Bounce recovered only 34.5% of mean receiver Y. Three-step Walk recovered 33.3%. The reference's first reflection already provided 99.4% of converged Y. Test a wider, denser set of paths with triangle visibility to address missing spatial support. Keep the same unscaled and mean-matched error tests.

## Measurements

![Shadowed grain transport, open, matched and blocked](evidence/reference.webp)

Read each panel as a top-down view of the shadowed grain. The light arrives from its left neighbor. Black is zero contribution, slate is outside the receiving footprint. Rows show open transport, the same open result after brightness matching, and the unscaled blocked case. The common display transform raises clamp(RGB / 0.2, 0, 1) to the power 1/2.2. Each source sample fills an 18 × 18 block.

| Method | Open mean Y | Open RGB MAE | Gain | Matched RGB MAE | Blocked mean Y |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reference | .009632 | 0 | 1 | 0 | 0 |
| Reference first bounce | .009574 | .000066 | 1.006 | .000038 | 0 |
| Disabled | 0 | .010627 | — | .010627 | 0 |
| Four taps | .014488 | .007556 | .665 | .005532 | .014488 |
| Inside | 0 | .010627 | — | .010627 | 0 |
| Bounce | .003324 | .006960 | 2.898 | .003306 | 0 |
| Walk | .003206 | .007090 | 3.004 | .003229 | 0 |
| [Dense](dense.js) | .006032 | .003973 | 1.597 | .002957 | 0 |

Y uses linear weights (0.2126, 0.7152, 0.0722). RGB MAE averages the absolute linear error over all 93 channel samples. The [raw data](evidence/reference.json) retain per-channel errors. Mean matching tests spatial and color differences after scaling, without changing any implementation or asserting that a gain would conserve energy.

**Interpretation.** The probe draws almost uniform warm blocks and keeps them behind a ridge. Normalizing it still leaves the blocked grain as bright on average as the open reference. Inside correctly stays within the source label. Bounce resolves a gradient and Walk adds little in this low-return case. Dense brings the open mean to 62.6% of the reference. It reduces raw error by 43% versus Bounce and matched error by 11%. The blocked receiver is dark for all new methods. This result alone cannot validate the candidate visibility checks. Raising column 10 changes five normals on each cap and five direct source values. With visibility bypassed, Bounce, Walk and Dense still return zero on this receiver. The all-pairs reference does respond to bypass, with mean Y rising from zero to .001474 at fixed blocked geometry. Use the [matched axial and diagonal tests](METHOD.md#controlled-tests) to evaluate the candidate rejection rules. Dense still misses energy. Its finite radius, equal projected areas and different treatment of grazing paths can all matter. A single masked light, two smooth caps and one lattice phase cannot settle behavior across packed or translucent materials.

## Reproduce

From the D3 directory with the pinned SRR installation, Node and render dependencies, run the following command twice. The second invocation checks checkpoint reuse.

```sh
python -B research/d3-07-granular-light-scattering/reference.py .runs/light/reference
```

Inspect the review packet and both artifacts in the output directory. Use a fresh directory after changing implementations. The quantitative target is the converged discrete diffuse solution. The comparison does not measure the full camera frame, energy of the artistic base shader or measured physical radiance.
