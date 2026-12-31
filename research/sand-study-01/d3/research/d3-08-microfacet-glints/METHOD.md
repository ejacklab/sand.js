# D3-08 · From mineral faces to pixel footprints

## What is already in the image?

[Study 01](../../../study.js#L76-L155) stamps overlapping grain caps and ten shell accents into one heightfield. A stamp can be buried or survive as only a few grid samples. Mineral red is an authored brightness attribute. The texture contains no crystal orientation, dielectric index, grain ID or facet count. The [vertex and surface shaders](../../../study.js#L193-L228) reconstruct a normal from heights and interpolate it alongside material and light visibility. The fitted sun visibility can exceed one.

| Source | Dependency | Appearance and diagnostic |
| --- | --- | --- |
| Direct glint | `5.8 max(N·H,0)^116 sunVis red^1.3`, colored (1, .66, .39) | Narrow, view-dependent flecks. The half-vector H bisects light and view. Turn this term off to isolate its display contribution. |
| Artistic sparkle | `smoothstep(.68,1,red)^4 smoothstep(.43,.90,N·L)^2 sunVis` with gain (1.4, .99, .57) | Bright minerals facing the light. Independent of the eye direction at a fixed surface sample. |
| Pale mineral | `red^6 sunVis` with gain (.51, .32, .23) | Broader responses on pale caps and shells even away from specular alignment. |
| Remaining sand | Mineral albedo multiplied by sky, sun and occlusion | Bright texture remains when the other three terms are disabled. |

The [stock D3-08 probe](../../modules/d3_08_glints.py) changes only the direct lobe. For a uniform pixel, axis variance is 1/12. The probe averages two angular variances into `s² = (|Nₓ|² + |Nᵧ|²)/24`. At strength one it sets `m = 116/(1+116s²)` and multiplies the new cosine power by `(m+2)/118`. That preserves a cosine-weighted integral around the lobe axis. It gives no guarantee of equal energy across interpolated, partly occluded pixels. It loses information about the direction of maximum variation.

[The focus pass](../../../study.js#L245-L274) reads a cached eight-bit square-root encoding of the surface. A channel reaches the nominal ceiling at linear radiance 1/0.45, with rounding near that limit. Filtering occurs before squaring, followed by 52-sample averaging, color mapping, gamma and dither. Saturation and nonlinear encoding make independent removal effects non-additive. A raw channel of 255 indicates ceiling contact and cannot recover the unclipped value. Direct-light measurements use a separate float target.

## Sources and selection

* Beach quartz varies in shape, wear and surface microtexture. [Itamiya et al., 2019](https://doi.org/10.1186/s40645-019-0287-9) document that variability by microscopy. [Crystal quartz optical data](https://www.crystran.com/optical-materials/crystal-quartz-sio2/) give ordinary and extraordinary indices around 1.544 and 1.553 at 0.6 μm. The ideal normal-incidence air interface reflects about 4.6% with `((n−1)/(n+1))²`. The study cannot determine each grain's optical axis. We keep the original highlight gain and compare sampling behavior. The [Module 02 study](../d3-02-pbr/README.md) addresses the physical lobe itself and reports its energy defect.
* [Olano and Baker, LEAN Mapping](https://userpages.cs.umbc.edu/olano/papers/lean/) preserve distribution moments for filtering. [Kaplanyan et al., Filtering Distributions of Normals for Shading Antialiasing](https://diglib.eg.org/items/8a23c0fd-2da5-4ade-8c69-6426e074da49) motivate filtering an angular distribution over a projected footprint. Screen derivatives are available immediately. A stored hierarchy would need extra textures, a common tangent frame and a policy for partially buried grains. We chose a local anisotropic approximation.
* [Yan et al., 2014](https://rgl.epfl.ch/publications/Yan2014Rendering) integrate the distribution of normals within a pixel to recover concentrated reflections. The study has explicit heightfield triangles but no searchable distribution over a separate fine normal map. Four local evaluations test how much within-triangle integration can recover. Full rerasterization supplies the more expensive comparison.
* [Jakob et al., 2014](https://rgl.epfl.ch/publications/Jakob2014Discrete) model finite reflecting populations. [Deliot and Belcour, 2023](https://arxiv.org/abs/2306.05051) distribute binomial counts across anisotropic grids. A stable finite population is an alternative to smoothing existing reflections. We test a small threshold approximation, omitting the hierarchy. Frame-random noise, screen-fixed glitter and switching abruptly between cell sizes would confound camera movement. Temporal accumulation would require motion vectors, disocclusion handling and history absent from the study. We deferred these choices.
* The three experiments are independent adaptations of these ideas. No publication's complete implementation or measured material is reproduced.

## Implementations

The [case generator](models.py) applies each change to the verified original source. Open the generated page to inspect the exact GLSL. All filters run before the original focus pass.

### A · Elliptical variance

For a small angle θ, `cos(θ)^116 ≈ exp(−58 θ²)`. Approximate θ² by the squared chord length `|r|²` where `r = N−H`. Let the columns of `J` be the screen derivatives of r. Approximate the uniform pixel by a Gaussian with the same second moment. Integrating the lobe over the locally linear change `r + J δ` yields

```text
k = 116 / 12
M = I + k JᵀJ
z = Jᵀ r
micro = exp[−58 (rᵀr − k zᵀM⁻¹z)] / sqrt(det M)
```

The 2 × 2 solve preserves the long and short footprint axes and their correlation. The determinant scales the peak. A different facet across the pixel edge can invalidate this extension. The local Gaussian also has support beyond the pixel. In the middle view, all eight false isolated spikes in A came from point samples below 0.17. The [targeted follow-up](FOLLOWUP.md) limits A to the original point value. This is A1. It cannot create a brighter point, and it systematically discards some valid off-center light. Compare against a point image scaled to the same average.

### B · Four local samples

For each combination of ±¼ pixel offsets, extrapolate the unnormalized normal, half-vector, mineral red and visibility from their screen derivatives. Normalize the direction vectors, bound the two attributes and evaluate the original glint. Average four results. The center of each quarter covers a different section of the pixel. This does not query neighboring triangle coverage. A steep extrapolated slope or visibility transition can create a highlight that belongs to none of the true covered facets.

### C · Finite facet thresholds

Anchor a hash to `floor(worldXZ / 2.26)`, a two-grid-cell proxy for a facet group. Test four fixed thresholds against the point lobe p. For independent uniform thresholds the reflected fraction would have expectation p and variance `p(1−p)/4`. Here channels two and four share the same hash product with different offsets, so that variance formula does **not** describe the implementation. Cells are unrelated to actual grain boundaries. The hash changes abruptly across their edges. Fade the fraction toward p between 3,900 and 8,100 study units as a simple proxy for increasing footprint. This assumes a fixed field of view. The near case challenges temporal coherence. The far case approaches point sampling. Failure applies to this cheap approximation. A full distributed-binomial implementation remains untested.

## Measurements and reference construction

The [frozen protocol](PROTOCOL.md) precedes the candidate runs. Full frames share seed 83704216, 2,304 × 2,560 source field, 11,796,480 submitted terrain triangles, camera range 5,400 and pitch 0.40. The initial focus row is 0.352. [Ten independent scripts](models.py) cover the controls and treatments. The [measurement program](measure.py) uses display luma `Y = .2126 R + .7152 G + .0722 B`. Subtract the matched off image. Pixels gaining at least 16 codes are grouped by eight-neighbor connectivity. One-pixel components are singletons, which can include legitimate glints. Two codes define spread. Sharp-bank detail averages horizontal and vertical absolute luma differences in x [270,650), y [390,460). Hollow standard deviation uses x [515,770), y [350,400). The shell control uses x [1244,1422), y [533,643). All these rectangles are top-left and half-open.

[The raster experiment](motion.py) scales eye position and view translation together to 4,050, 5,400 and 7,560 units. It keeps the original projection angles, light, seed and material. A sub-frustum extracts 240 × 160 **terrain** pixels, centered at (1850,1200) from bottom left in the original view. Centers in the other views scale the offset from the optical axis inversely with range, rounded for pixel alignment. This follows approximately the same flat-bed point. Relief introduces parallax. Each rightward sampling shift is 0, 0.25, 0.5, 0.75 or 1 terrain pixel. The last position samples a neighboring column and repeats much of the first phase. These are correlated observations.

The test packs independent scalar glint expressions from the same generated shaders into float channels. It rerasterizes for each native phase. A separate draw covers an extra column at eight times the linear resolution. Each phase averages an aligned 8 × 8 block, so visibility, grain transitions and nonlinear shading are actually sampled. Repeat at 4 × 4 as a convergence check. A negative interpolation residual of approximately −1.2 × 10⁻¹³ occurred. The diagnostic clamps residuals to zero and rejects anything below −10⁻⁵ or nonfinite. This guard does not change the full renders. C gets an additional reference using its own cell pattern. A and B aim to integrate the original lobe, so filtering their dense references again would change the target.

For direct red x and the dense target t, the spatial score is `RMS(x−t)` over five frames and the motion score is `RMS(Δx−Δt)` over four consecutive differences. Equal-mean comparisons remove uniform brightness as an explanation. The pooled energy ratio is `Σx / Σt`. It is a signal integral within the crop, with no claim about hemispherical reflectance. Bright retention counts samples reaching half their reference value among those with t ≥ 0.10. False spikes require x ≥ 0.25, t < 0.10 and eight neighbors below 0.25. Ignore the outer pixel for the spike test. Keep time-varying spatial changes in t. Freezing highlights would otherwise give a deceptively good motion score.

A [second measurement](bench.py) uses full single-sample scenes shifted by the same phases at the original range. It compares variant minus matched off in decoded raw luma and in displayed luma after the actual lens. The crop is [1730,1970) × [424,584) on the cache and [1169,1331) × [287,395) at output. These measurements have different units. The post-focus test measures variation only. No supersampled lens reference was used. The full-size color frames are independent of the packed float checks.
