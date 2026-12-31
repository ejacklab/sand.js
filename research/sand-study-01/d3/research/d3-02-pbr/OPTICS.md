# Direct reflection on the Study 01 grains

[Findings and images](README.md) · [Shader source](models.py) · [Angular measurements](evidence/optics.json)

## What the literature establishes

* [Voss, Chapin, Monti and Zhang, Applied Optics 39 (2000), p. 6205, Fig. 11](https://web3.physics.miami.edu/~voss/ken/RefPapers/037_VCMZ_AO_2000.pdf#page=9) measured dry construction sand at 658 nm. Its response was nearly diffuse with overhead illumination. At 65° incidence from the normal, the reported reflectance factor was roughly 0.32 at nadir, 0.90 at the specular peak and 0.70 at the backscatter peak. A dry sample can have a directional highlight. Those values describe an aggregate, different sand and different angles. We never fit display pixels or an individual grain to them.
* [Kimmel and Baranoski, Optics Express (2007), sections 4.2–4.4 and footnote 3](https://www.npsg.uwaterloo.ca/resources/docs/opex2007.pdf#page=18) model particulate sand using interfaces inside a much richer transport system. They apply Fresnel reflection at the small facet normal and use the ordinary quartz index in their approximation. Their particle shape model does not establish a winner among the three distributions here. We omit internal paths, grain-to-grain transport, absorption, polarization and a separate backscatter mechanism.
* [Ghosh (1999), quartz dispersion data](https://doi.org/10.1016/S0030-4018(99)00091-7) and the [ordinary-ray coefficient record](https://refractiveindex.info/?shelf=main&book=SiO2&page=Ghosh-o) motivate using 1.54424 near the sodium D line as a single visible-light index. Treating every exposed patch, including shell accents, as an air/quartz dielectric is a controlled assumption. Study 01 supplies no mineral assay, roughness map or calibrated grain scale.
* [Walter, Marschner, Li and Torrance (2007), sections 4–5](https://www.graphics.cornell.edu/~bjw/microfacetbsdf.pdf#page=6) give the reflection kernel, dielectric Fresnel equations and slope models, including Beckmann, cosine power and GGX. [Heitz (2014), Eq. 99](https://jcgt.org/published/0003/02/03/paper.pdf#page=44) motivates height-correlated Smith visibility. [Ngan, Durand and Matusik (2005), section 4.2](https://www.merl.com/publications/docs/TR2005-151.pdf#page=7) compare fits with multiple specular lobes. Their material-dependent result makes the mixture a useful challenge, without establishing its benefit for sand.

A normalized cosine-power model would preserve the existing profile. For this experiment we preferred a matched pair of contrasting slope tails and a test of whether two widths improve the result. A second short-tail family would be difficult to distinguish from Beckmann near our starting width. Changes to sky, granular light transport, normal filtering, sparkle, tone mapping and wet surfaces would confound the question or cross module boundaries.

## Common model

Unit vectors **L** and **V** point toward the light and camera. **N** is the shader's interpolated normal after normalization. **H** is the normalized sum **L** + **V**. Write `l = N·L`, `v = N·V`, `h = clamp(N·H,0,1)` and `c = clamp(V·H,0,1)`. Both l and v must be positive. The scalar passed to the original color code is

```text
glint = sunVis × l × f
f     = D(h) × G₂(l,v) × F(c) / (4 l v)
G₂    = 1 / (1 + Λ(l) + Λ(v))
```

Here D is a projected-area-normalized microfacet normal distribution. Visibility G₂ accounts for masking toward the viewer and shadowing toward the light at the unresolved facet scale. Existing terrain visibility and occlusion stay as authored. Using the same scale for both mechanisms could count some occlusion twice. We keep the legacy specular tint and apply the projected light factor once. No brightness normalization against the measured frames was applied.

For unpolarized light entering a dielectric with relative index η, use

```text
t = sqrt(1 − (1 − c²)/η²)
F = ½ [ ((c − ηt)/(c + ηt))² + ((ηc − t)/(ηc + t))² ]
```

For η = 1.54424, F at normal incidence is 0.045758 and approaches 1 at grazing. The central viewing direction and fixed sun give c ≈ 0.472. The exact value there is 0.1064 compared with about 0.0794 for the shipped Schlick estimate with F0 = 0.04. This is a facet-angle comparison. The full images also differ in width and tint dependence, so they cannot attribute an image change to Fresnel alone.

## Three independent hypotheses

**1 · GGX.** Heavy slope tails admit more oblique facets. The form below combines D with correlated Smith masking. The [shader](models.py#L33-L42) cancels factors before division.

```text
D = α² / (π [1 + (α² − 1) h²]²)
Λ(x) = (sqrt(1 + α² (1 − x²)/x²) − 1) / 2
```

**2 · Beckmann.** Gaussian slopes suppress large deviations. Use the short rational fit for G₁ in Walter et al., Eq. 27. The shader expresses Λ directly and floors it at zero to avoid a fitted G₁ above one. A small positive floor protects h² and the square-root argument at the poles.

```text
D = exp((h² − 1)/(α² h²)) / (π α² h⁴)
a = x / (α sqrt(1 − x²))
Λ(x) = 0                                                  if a ≥ 1.6
       max(0, (1 − 1.259a + 0.396a²)/(3.535a + 2.181a²)) otherwise
```

**3 · Two GGX widths.** A fraction w uses α = 0.08, the rest α = 0.24. Mix the two complete projected responses after evaluating their separate visibility terms. A common Fresnel factor can be taken outside the weighted sum. The weights are nonnegative and sum to one. The model treats the populations as unresolved patches with no cross-masking between them.

**Matching the starting point.** The original exponent 116 corresponds to a *normalized* cosine-power density with peak (116+2)/(2π) = 59/π. Setting the peak of each single distribution to this value gives α = 1/√59 ≈ 0.13018891. Matching `w/0.08² + (1−w)/0.24² = 59` gives w = 0.2998. This matches only the peaks of the three new densities. It does not equate outgoing brightness, angular half-width, RMS slope or the original gain of 5.8. Widths in the table are α directly. The shipped module instead squares its roughness estimate.

## Physical checks and negative controls

[The angular test](optics.py) executes the actual scalar GLSL in an RGBA32F target. Set mineral tone and sun multiplier to one. This is a white-light control on the direct term. The original does not define a BRDF, so we ask what would happen if we interpreted its additive term as projected reflection. With N = V its integral is analytically `4π × 5.8 × (1 − 2⁻⁵⁹)/59 = 1.235338`. That violates a unit energy budget under this interpretation. The half-strength blend also retains nonzero back-side response. Neither observation says the final displayed pixel must clip.

For each fixed v integrate the projected term over the incident hemisphere using midpoints uniform in azimuth and cosine. The table shows 2048 × 512 samples per view. The 1024 × 256 grid is the convergence check. Swap input and output directions after removing the projected cosine and divide the absolute BRDF difference by the larger of one and the two BRDF values. Test one back-side vector against a front-side vector in both orders. Check the exact Fresnel helper at four angles and reject negative or nonfinite samples.

| Model | v = 1 | v = 0.5 | v = 0.2 | v = 0.05 | Back-side response |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 1.23517 | 0.61693 | 0.23757 | 0.08142 | 0.62212 |
| Probe 50% | 0.63740 | 0.34390 | 0.26481 | 0.27211 | 0.31106 |
| Probe 100% | 0.03963 | 0.07086 | 0.29206 | 0.46280 | 0 |
| GGX 0.13019 | 0.04497 | 0.08933 | 0.21249 | 0.31102 | 0 |
| Beckmann 0.13019 | 0.04576 | 0.09859 | 0.27098 | 0.45455 | 0 |
| Dual GGX | 0.04347 | 0.08020 | 0.18113 | 0.26598 | 0 |
| GGX 0.10 | 0.04530 | 0.09277 | 0.24319 | 0.35981 | 0 |
| Beckmann 0.11 | 0.04575 | 0.09833 | 0.28898 | 0.48582 | 0 |
| Beckmann 0.15 | 0.04577 | 0.09827 | 0.25513 | 0.42654 | 0 |

All new variants passed the sampled energy and hemisphere tests. Their worst reciprocity residual was below 0.000028 against the numerical check of 0.001. The [reviewer's independent CPU calculation](audit.py) integrated slope densities using 220 × 348 Gauss–Legendre points with azimuthal symmetry. Across all 36 comparisons the maximum absolute discrepancy was 0.000203. The CPU and GLSL forms share the same physical assumptions and Beckmann fit.

An initial reciprocity test failed for GGX at 0.01687. The test's shader built directions from approximate sine and cosine values and assumed they lay exactly on a unit circle. Normalizing that horizontal pair while preserving the requested vertical cosine reduced the residual to 0.000028 or less. Only the test generator changed. No model threshold was relaxed.

The white-light integral excludes the original artistic sun weight, diffuse shading, secondary sparkle, exposure and focus operations. Unresolved multiple reflections and transmitted light leave the single-scattering term. Passing these finite samples does not prove conservation for all inputs or the entire material.
