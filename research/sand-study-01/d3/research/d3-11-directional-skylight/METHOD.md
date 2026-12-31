# Sky transport, implementation and cost

## What the shader estimates

For a diffuse surface the incident factor multiplying albedo is the integral of L(ω) V(x,ω) max(0,N·ω) dω / π. L is incoming radiance and V is directional visibility. Normalization gives one for a unit environment without obstruction. A sharp sun needs a separate visibility test. The [study](../../../study.js#L118-L153) grades that test by terrain position and noise, so sunVis can exceed one. The sky, direct diffuse, glint, sparkle and bright mineral terms meet in the [terrain fragment](../../../study.js#L212-L228). The refocus pass uses their combined radiance. We change only sky. Define

- A as interpolated material AO. Higher means more open. It combines six scales of nearby height differences with a height grade.
- S = (0.069,0.071,0.068) A^1.32. The original sky is S plus a warm (0.005,0.0015,0.0004) floor.
- B = 1 − smoothstep(0.02,0.20,sunVis). This isolates strongly sun-shadowed areas without the local direct cosine. It remains an artistic proxy for where extra sky is useful.
- q = normalize(1,1,−1), a broad bright region above the sun's azimuth. u = N·q, P₂(u) = (3u²−1)/2. Strength is s.

The [implementation](sky.py) builds each case from the verified original. All incident strengths are experimental. There is no measured sky panorama or measured grain reflectance. The floor stays in every variant.

### Analytic hemisphere

For a white upper hemisphere and black lower one, integrating the projected visible disk gives (1+N.y)/2 without occlusion. This is the [Three.js hemisphere interpolation](https://github.com/mrdoob/three.js/blob/dev/src/renderers/shaders/ShaderChunk/lights_pars_begin.glsl.js). Gradient adds s B A (0.038,0.041,0.044) times this response. The direction-free first control uses 0.85. This form handles up/down orientation cheaply but cannot distinguish the sunward wall from the opposite one. The extra radiance overlaps pre-existing sky.

### Spherical harmonics and redistribution

[Ramamoorthi and Hanrahan, SIGGRAPH 2001](https://graphics.stanford.edu/papers/envmap/) give the diffuse irradiance expansion. Under the π normalization the first three bands multiply by 1, 2/3 and 1/4. We evaluate a rotated zonal polynomial directly. This represents a restricted environment with analytical coefficients. It requires no cube map or runtime projection.

1. For incident radiance 0.625 + 0.75t + 0.50P₂(t), t = q·ω, response is 0.625 + 0.50u + 0.125P₂(u). Replace only the hemisphere response in the first formula. There is no sharp solar disk.
2. A more directional environment 0.75(1+t)² has unit spherical mean. Its diffuse response T = 1 + u + 0.125P₂(u). Replace part of the original sky using Δ = s B S (T−1). Keeping the same AO power avoids applying a second occlusion factor to S. The first constant control sets T to 1.40.
3. Balanced and soft add 0.55 to T to correct underexposure. Their direction-free controls use T = 1.43, chosen to match H. Both include extra energy. This is a graded fill and has no global conservation guarantee.
4. Valley multiplies the balanced delta by 1 − smoothstep(0.45,0.70,A). Its control uses the identical mask and 1.43. Corrections vanish on open grains and tend to zero when A tends to zero. This adjustment can darken a face pointing away from q. It does not measure whether that face actually sees q. Conflating AO with sky direction or tagging the mask as physical visibility would overstate the result.

### Visibility-aware sky

[Pharr and Green, GPU Gems chapter 17](https://developer.nvidia.com/gpugems/gpugems/part-iii-materials/chapter-17-ambient-occlusion) discuss accessibility and the average unblocked direction. [Sloan et al., 2002](https://www.microsoft.com/en-us/research/wp-content/uploads/2017/01/prt.pdf) precompute transfer for low-frequency lighting. Here an existing elevation texture makes a local horizon test feasible without a new transfer asset.

For a horizontal receiver, the cosine-weighted integral above elevation h relative to the open hemisphere is cos²(h). Per vertex take the largest nonnegative height slope m in each of eight compass directions at offsets 1, 4 and 16 grid steps, including diagonal distances. Clamp edge coordinates. Average 1/(1+m²) over **all** eight, including blocked directions. Multiply by the original broad height grade, interpolate, and substitute for A times hemisphere response in the added term. This avoids reapplying local AO to that term. The base sky still overlaps it. The mask is a coarse horizontal approximation, with no bent direction or exact tilted-normal transfer. At adjacent grains it can miss a ridge entirely. A dense transfer bake would need new storage and invalidation after moving grains. The sparse trial already lost to gain so no bake was justified here.

## How neighboring modules constrain the interpretation

- [D3-02](../d3-02-pbr/README.md) and [D3-08](../d3-08-microfacet-glints/README.md) address the direct lobe and its sampling. Changing them would confound highlight retention.
- [D3-05](https://github.com/ejacklab/sand.js/tree/8d87783082ea6b2284557be3c06ae3653c60a0e3/research/sand-study-01/d3/research/d3-05-depth-of-field) and [D3-10](../d3-10-hdr-tone-mapping/README.md) motivate raw and display evidence. We retain the original byte intermediate and lens so the pilot comparison remains valid.
- [D3-07](https://github.com/ejacklab/sand.js/tree/e1b4146e799c9640cfc7cfba3fe278ba4111cb96/research/sand-study-01/d3/research/d3-07-granular-light-scattering) identified bounce leakage. [Meng et al., 2015](https://cgl.ethz.ch/publications/papers/paperMeng15a.php) model transport within granular media. This experiment includes neither a new intergrain bounce nor transmission. Stacking both sky lift and scattering could count indirect energy twice.
- [D3-09](https://github.com/ejacklab/sand.js/tree/dea25fca71b5da17bbaed2e844c745e9633470d6/research/sand-study-01/d3/research/d3-09-micro-shadowing-ambient-occlusion) motivates separating sky access from sun blocking. Its AO replacement would change the distribution used by the valley mask. No combined variant was needed to answer this isolated question.

## D1 and D2

[Initial timing samples](evidence/initial.json) and [follow-up samples](evidence/final.json) include a warm-up then three rotating rounds per case. Medians below are seconds per terrain draw through glFinish. CPU is whole-process time summed over threads. Exclude setup, focus and readback. These are two batches on an Intel Core i7-14700F under Linux using ANGLE 2.1.27045, Vulkan SwiftShader 5.0.0 and OpenGL ES 3.1. Other work overlapped the runs. Visibility is clearly expensive here. Small differences cannot establish a speed ranking.

| Batch and method | Wall | CPU | Added nonblank shader lines | Incremental work |
|---|---:|---:|---:|---|
| 1 original | 1.649 | 11.468 | 0 | Reference |
| Pilot | 1.503 | 11.581 | 3 | Smooth gate, dome, power |
| Gradient | 1.495 | 11.451 | 3 | Gate and linear interpolation |
| SH | 1.638 | 11.298 | 4 | Gate, dot and quadratic |
| Horizon | 7.480 | 51.676 | 16 | 24 additional elevation fetches per vertex and scalar varying |
| Low horizon | 7.166 | 52.893 | 16 | Same work at lower strength |
| Redistribution | 1.621 | 11.283 | 4 | Dot, quadratic, AO power |
| 2 original | 1.687 | 11.467 | 0 | Reference |
| Balanced | 1.563 | 11.395 | 5 | Redistribution plus constant |
| Soft | 1.540 | 11.517 | 5 | Same work at lower strength |
| Valley | 1.720 | 11.825 | 5 | Balanced plus smooth AO gate |
| Valley matched | 1.590 | 11.496 | 3 | Two gates and scalar response |

Source counts are net increases. All variants have zero new passes, precomputation stages, material bindings, texture allocations or production dependencies. The 2304 × 2560 elevation and mineral pair uses 45 MiB in texel data. Added persistent texture storage is zero by inspection. Horizon adds one interpolated float and vertex work proportional to grid size. Others add per-fragment arithmetic and no fetches. Actual device memory, instruction counts, power, mobile cost and hardware GPU time were unavailable.

Estimated implementation difficulty is low for the hemisphere and moderate for the single-site SH polynomial. Its axis, constant term, two gates and strength must remain documented. Horizon requires coordinated edits in both stages, boundary handling and synthetic blocker tests. No fresh-agent implementation time was measured.
