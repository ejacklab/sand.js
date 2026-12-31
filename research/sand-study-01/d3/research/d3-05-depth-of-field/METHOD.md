# How a focus change moves light across the sand

[Study and recommendation](README.md) · [Decision record](PROTOCOL.md) · [Checks and reproduction](VERIFY.md)

## The original camera

The [surface](../../../study.js#L5-L13) is a seeded 2304 × 2560 heightfield. The [perspective camera](../../../study.js#L158-L177) looks at the origin from (0, 2160, 5400√0.84). The original sun direction is proportional to (1, 0.29, −1). All regular tests use that projection, terrain, material, light, seed 83704216 and output of 2048 × 1152. The [grain close-up](closeup.py) has its own matched set with a narrower projection. A finite aperture necessarily samples multiple pupil positions around the same central camera.

The [first draw](../../../study.js#L211-L241) stores the visible surface once in a 3031 × 1704 RGBA8 target on these machines. RGB encodes the square root of 0.45 times scene radiance. Bright values can saturate before the lens sees them. Alpha stores the clamped world-Z component of the vector to the eye, offset by 3500 and divided by 3200. Camera pitch makes this different from axial depth and distance along the ray.

The [second draw](../../../study.js#L242-L295) gathers 52 taps with a pixel-dependent rotation. The legacy radius in display pixels is

```text
(2048 / 1672) × (0.52 + abs(alpha − focus) × slope)
slope = 5.4 behind focus, 13.8 in front
```

That leaves a 0.637 px radius even at exact focus. For each interpolated RGB sample the study squares the encoded value, then averages, scales by 1/0.45, applies a per-channel shoulder, gamma 1/2.2 and a small screen-fixed dither. The [D3-05 probe](../../modules/d3_05_dof.py) retains the same camera and taps. At amount 1 its weights fade to zero as absolute depth difference grows from one to four alpha codes. This helps an isolated sharp ridge. It can also freeze an edge in a region that should be blurry.

The no-blur control uses one lookup, then the same display transform and dither. The original and prototype in the radius-32 comparison are the actual unaltered lenses. For the weaker comparison we multiply their slopes by 12/32 and leave the floor intact. These are explicitly labeled adaptations. Neither legacy curve has a calibrated f-number.

## From the aperture to a pixel

Rays through a finite pupil meet on the focused plane and diverge on either side. The reference integrates visibility and illumination across that pupil. See Cook, Porter and Carpenter, [Distributed Ray Tracing (1984)](https://doi.org/10.1145/800031.808590), and Pharr, Jakob and Humphreys, [Projective Camera Models, §5.2](https://pbr-book.org/4ed/Cameras_and_Film/Projective_Camera_Models). A round, uniformly transmitting aperture provides a testable geometric point response.

For vertical texture coordinate u measured from the bottom, let c = √0.84 and t = (u − 0.5) × 940.5 / 5400. A ray with axial depth Z advances Z(c + 0.4t) in world Z. For the row control, y increases from the top. Intersect that row with the zero-height plane, just as the original controls do. The resulting [lens equations](lens.glsl) are

```text
Z = (3500 + 3200 × alpha) / (c + 0.4t)
v = (y − 0.5) × 940.5
F = 5400 − c × v / (0.4 + c × v / 5400)
P = 5400 × 2048 / 1672 = 6614.354 pixels
signed blur radius = R × P × (1/Z − 1/F) pixels
```

F and pupil radius R use the same units as Z. Positive means near. Zero means the ray hits the focus plane. The circle of confusion has **diameter** twice the absolute value. A pupil translation d shifts a projected point by P × d × (1/F − 1/Z), which gives the radius above when |d| = R. Fixing P while refocusing holds framing constant. The experiment omits focus breathing and exposure changes.

| Top-down focus row | Axial F | Radius range at R = 12 | Radius range at R = 32 |
| ---: | ---: | ---: | ---: |
| 0.180 | 6190.539 | −1.22 to +4.92 px | −3.27 to +13.13 px |
| 0.352 | 5738.953 | −2.23 to +3.91 px | −5.96 to +10.44 px |
| 0.750 | 4910.133 | −4.57 to +1.58 px | −12.18 to +4.21 px |

These ranges come from [visible terrain](evidence/results.json). A tap instead uses the nearest covered cache texel at the supplied x and y, with that texel's center ray. Interpolating the four depths can pick air above the bank. Color sampling stays continuous. Arrow keys move the nominal row by 0.04 and return to the ground-plane rule. R and double-click restore the 0.352 plane. There is no depth readback to JavaScript.

## Why these three candidates

The study discards the terrain after the initial render. A postprocess can refocus from this cache in a single draw. A fully sampled camera is useful as an independent offline comparator. Rebuilding and shading millions of triangles per pupil sample would change the interaction model. A uniform Gaussian gives no hard pupil boundary and no near-occlusion rule. We kept a circular aperture and compared three ways of choosing which visible colors contribute.

| Candidate | Principle and advantage | Failure mechanism |
| --- | --- | --- |
| A · disc | For each output pixel gather a disc of its own radius. Equal-area radii and a golden-angle rotation stratify the pupil. This is a simple local approximation on nearly continuous surfaces. | A blurred far receiver can borrow a focused foreground. A focused background has no reason to look for a defocused object in front. |
| B · bilateral | Use A's positions and attenuate an axial depth difference from 16 to 64 units with a smooth cubic ramp. Normalize the surviving weights, falling back to the center. | The thresholds are scene-specific. Two surfaces both out of focus can appear as sharply separated layers. |
| C · layers | Spend half the taps on the receiver and half searching for overlapping nearer sources. Composite their estimated coverage over the receiver. | Fewer primary samples give a noisy point response. The cache has no hidden surface to reveal. Coverage estimates can over- or underfill the silhouette. |

The [builder](build.py) constructs every method from the verified original. The [shader](lens.glsl) shares the lens geometry and rotation. Tap i has normalized radius √((i + 0.5)/N) and turns by approximately 137.5° per step. Pixel rotation is deterministic. C uses the same directions for its two discs. These are independent simplified tests informed by Hammon's [Practical Post-Process Depth of Field](https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-28-practical-post-process-depth-field) and AMD's [FidelityFX Depth of Field](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/depth-of-field/). We do not reproduce an engine's tile classification, temporal filtering or complete compositing system.

### How C estimates coverage

Write b for the signed center radius and s for a sampled radius. A nearer sample loses weight in the primary disc as s − b rises from 0.1 to 1 px. Search the second disc out to L, the positive radius at axial depth 4400. The measured nearest depth was 4473.11. This bound must be reconsidered if the eye or terrain moves. If L is zero there is no foreground contribution.

A candidate at distance d from the receiver must reach it and be nearer. Its weight is

```text
smoothstep(−0.5, 0.5, s − d) × smoothstep(0.1, 1, s − max(b,0))
    × (L / max(1,s))²
```

The area ratio compensates for sampling a source disc through a larger search area. Average the source colors with these weights, then mix over the primary estimate using the clamped mean weight. The one-pixel floor and smooth gates stabilize sampling. They are approximations. No single depth can recover two occluding layers or a reflection's virtual depth.

### What changed after the first tests

1. **Layers 64** doubles the budget alone. **Linear 32** instead decodes before interpolation in a separate [half-float pass](pyramid.js) using [this fragment](decode.glsl). Level zero contains squared RGB and the original alpha. The filtered color fades in from 0.5 to 2 px to keep the pinhole response at focus. For a white point on black, squaring an interpolated value t gives t². Its integrated two-dimensional tent response is (2/3)² = 4/9. This explains the roughly 44% point energy in the original and unfiltered A.
2. **Pyramid** samples a prefiltered level with footprint 1.5 × radius × (cache width / output width) / √N, clamped to at least one texel. N is the per-disc count. The log₂ of that footprint selects the mip level. It fills empty samples and broadens the rim. **Guard** blends back to decoded level zero when the filtered depth differs from the local depth by 0.5 to 2 alpha codes.
3. **Selective** lets defocused background samples mix. It restores rejection as the nearest signed radius rises from −1.5 to −0.5 px. Interpolated alpha can hide a sharp neighbor. **Closest** checks the nearest of the four contributing texels whenever the primary weight is below one and the sample appears more than 0.5 px behind focus.
4. **Mixed** also checks the center. When the nearest addressed texel is sharp but its bilinear depth implies a significantly farther surface, fade the center radius toward zero. Both ramps span 0.1–0.5 px. This is a narrow response to a measured subpixel edge failure. It can keep some background in a mixed pixel too sharp.

### What changed in A after the real boundary test

A defocused lip can have a wider or narrower image than the sand just behind it. At far focus, the first disc undershot a bright lip by 78 mean RGB levels at (506,426). The same method pulled too much light across a distant bank at (50,36). We retained the initial disc and isolated five changes in a [second radius estimate](silhouette.glsl).

1. **Silhouette** reads eight depths around a circle whose radius is the larger of the receiver radius and the near search reach. Four more cardinal probes use the smaller of that span and the receiver radius floored to two pixels. Let h be the largest signed radius among the receiver and probes. Blend the color disc from |b| to |h| using smoothstep(0.25, 0.8, h − b). The closest surface can now spread over a focused receiver. It can also shrink the disc to zero right behind a sharp object.
2. **Masked** restores |b| in that last case. The restore amount is smoothstep(0.1, 0.5, h − b) times one minus smoothstep(0.25, 1, |h|). For each color tap with signed radius s, remove this same fraction times smoothstep(0.1, 0.5, s − b) from its weight. Normalize the remaining samples. **Filtered** applies C's guarded color pyramid to the same estimator.
3. **Bounded** checks one more depth toward the winning probe, at distance |h|. Let its signed radius be k. If that sample is still at the receiver depth, the lip may be too far away to cover this pixel. Use the larger of the previous restore amount and smoothstep(0.1, 0.5, h − b) times one minus smoothstep(0.1, 0.5, k − b). The [striped target](texture_test.py) tests this case explicitly. The direction can still miss a thin or slanted edge.
4. **Bounded with filtering** (`bounded_filter`) keeps that reach check and uses the guarded linear pyramid. This is a separate test of highlight energy at the same color tap count. Its larger footprint and extra texture reads have costs even when the region contains no isolated glints.
5. **Combined** applies Mixed's center correction before the Bounded probes. **Combined + filter** also enables the guarded pyramid. The two variants isolate improvements to depth selection and color integration. Neither requires a second geometry draw.

All of these retain a single **color** disc. C estimates a distinct foreground coverage term. Each probe only approximates visibility. We never infer the true color of occluded sand from the depth field alone.

## Reference and scale

The [independent camera](aperture.py) translates the eye on the pupil, keeps its axes fixed and shears the frustum so the focus plane stays stationary. Each equal-area annulus contributes four positions related by quarter turns. Every view redraws the real mesh and its view-dependent glints. We sample the same encoded target at output resolution, decode, average in linear light and apply the study's shoulder and gamma once. Dither is omitted for the reference. Even an infinite number of these views would retain the original rasterization, material, finite cache resolution and radiance clipping. Separate pupil halves are a deterministic sensitivity check.

The study gives no physical size per unit. To explore scales, assume a 36 mm image width, magnification m = i / (F × k), image distance i = 36 × P / 2048 mm and scale k mm per unit. Solve the thin-lens equation for focal length f = 1 / (1/i + 1/(F × k)). A nominal f-number N gives R = f / (2Nk). These are alternative interpretations of the same projection. The [close-up](closeup.py) multiplies P by five, shifts the projection to the D3-02 grain and focuses on its actual surface. No mesh or lighting change is involved.

Acceptable sharpness depends on magnification, viewing size and distance. The half-pixel radius criterion is specific to this output. The [ZEISS discussion of depth of field and bokeh](https://www.zeiss.com/photonics-and-optics/us/photography/blog/zeiss-legacy-insights-depth-of-field-and-bokeh-.html) also describes vignetting and aberrations. Neither those effects nor iris blades or focus stacking enter the three candidates.

### How much optical sharpness could the grain model overstate?

For an ideal symmetric lens the [working f-number](https://www.edmundoptics.com/knowledge-center/application-notes/imaging/lens-iris-aperture-setting/) is approximately N(1 + m). At 1.007× and nominal f/32 this becomes 64.23. At wavelength 550 nm the [diameter to the first dark ring](https://www.edmundoptics.com/knowledge-center/application-notes/imaging/limitations-on-resolution-and-contrast-the-airy-disk/) is approximately 2.44λN(1 + m), about 86 µm or 4.90 output pixels at our assumed sensor pitch.

The extra [diffraction test](diffraction.py) reproduces the geometric 32-view grain image by hash. It convolves the central linear-radiance crop before display mapping, using the circular [Airy intensity function](https://docs.astropy.org/en/stable/api/astropy.modeling.functional_models.AiryDisk2D.html), (2J₁(x) / x)² with x = πr / (λ N(1 + m)). Each pixel integrates an 8 × 8 subgrid. Kernels have unit sum and symmetric, nonnegative weights. Comparing square half-widths 16 and 32 px tests truncation. We use green-light diffraction for every channel and a spatially constant kernel on a previously sampled image. This estimates sensitivity near focus. Strong defocus, actual pupil magnification, sensor response, the light spectrum and aberrations would require a more complete optical model.
