# What the atmosphere model measures

The scene determines how much radiance leaves a grain. Module 04 asks what reaches the camera along the segment from that grain. All three approaches run in scene-linear RGB after the sand surface calculation, before color encoding or focus. They share one [guarded insertion point](variants.py#L102-L110). The original [Study 01 terrain shader](../../../study.js#L211-L228) already supplies the view vector, radial distance and direction to the sun. The [stock module](../../modules/d3_04_atmosphere.py) assumes a clear interval followed by constant extinction and constant airlight.

## Why these three approaches

| Question | Independent model | Main benefit | Main limitation |
| --- | --- | --- | --- |
| Can a plausible distance scale alone help? | A · Uniform extinction and constant RGB airlight | A range in metres replaces two arbitrary scene-unit constants | Equal paths always see the same medium and source |
| Does it matter where the path crosses the dust? | B · Analytic exponential layer | A single closed form handles the denser air near the bed | One height scale acts on all wavelengths and the source stays fixed |
| Does the sun direction and wavelength matter? | C · Molecular and dust single scattering | Separates colored attenuation from directional light scattered toward the eye | Needs more physical inputs and approximates the height integral |

Each starts from the clear shader. B1 changes B's source only. C1, C2 and C4 vary the sampling of C only. The more expensive alternatives considered were terrain-shadowed volumetric transport and precomputed atmosphere tables. The former overlaps [Module 01](../d3-01-volumetric-lighting/README.md). The latter becomes attractive for a changing sky or a moving observer over much larger scales. [Bruneton and Neyret's 2008 method](https://doi.org/10.1111/j.1467-8659.2008.01245.x) integrates several scattering orders and solves sky radiance too. A fixed sky and sun let us ask the local visibility question without introducing a table generator, extra lookups or a changed environment.

## Distance and contrast

For a scene-linear surface color `S`, constant source radiance `J` and path optical thickness `τ`,

```text
T = exp(−τ)
L = T S + (1 − T) J
L₁ − L₂ = T (S₁ − S₂)    for two patches at equal range and direction
```

The additive term raises dark values while scattering out removes some of the original signal. The last equation describes linear differences. The ratio for Michelson contrast also depends on the pedestal from airlight. The final image passes through nonlinear color mapping and sometimes focus filtering. Measure those pixels separately. [Narasimhan and Nayar, CVPR 2000, Sections 2.1–2.3](https://cave.cs.columbia.edu/old/publications/pdfs/Narasimhan_CVPR00.pdf#page=2) give the attenuation and airlight model and its color implications.

**Range convention.** The [WMO Guide, Chapter 9 on visibility](https://vortex.plymouth.edu/~stmiller/stmiller_content/Publications/WMO8_1996/WMO8_1996_Chapter_09.pdf#page=4) defines meteorological optical range using 5% remaining luminous flux. Use `β₀ = −ln(0.05) / R` per metre. At 15 km this gives `0.0001997155 m⁻¹`. A 2% convention would use 3.912 in the numerator. The renderer approximates the luminous criterion with the green channel at datum height. A horizontal 15 km path above that datum can have higher transmission. An optical range is neither the furthest visible object nor a camera clipping distance.

**Stock control.** The original uses `τ = amount × 0.00009 × max(length(toEye) − 4200, 0)` and `J = (0.27, 0.23, 0.195)`. Its value at the onset is continuous, but the derivative changes abruptly. We used the original generator, including its onset, for both strength controls. On the metric scene the same numbers now act on metres. This is a scale diagnostic. Transferring study units directly has no physical justification.

**A.** Convert `length(toEye)` to metres, then use `τ = β₀ d`. Set the constant source to the center-ray dust and molecular mixture at the datum using the green extinction fractions. This gives RGB (0.3763, 0.3270, 0.3822) on the close study and (0.4214, 0.4046, 0.4395) on the 15 km dunes. This choice keeps [A and B](variants.py#L31-L68) identical except for density. Comparing either with the stock probe changes scale, onset and source together.

**B.** With camera altitude `h` and vertical displacement from camera to receiver `Δh`, integrate the density `exp(−height / H)` along the straight path. The [analytic daylight model of Preetham, Shirley and Smits, Section 4](https://www.graphicon.ru/oldgr/library/siggraph/99/papers/preetham/preetham.pdf#page=5) motivates this height-dependent column. The code uses

```text
u = Δh / H
τ = β₀ d exp(−h/H) (1 − exp(−u)) / u
```

For `|u| < 0.01` the final factor becomes `1 − u/2 + u²/6` to avoid cancellation and division by zero. Downward sightlines have negative `u`. At the same distance they traverse denser air than upward ones. With the same 15 km datum range the [3 km horizontal test](evidence/diagnostics.json) gives transmissions 0.553, 0.612, 0.755 and 0.937 at eye heights of 2, 36, 136 and 400 m. This is an altitude sensitivity test of the equation. No comparison camera moved.

## Light direction and color

The study's `V` points from the surface to the eye and `L` points toward the sun. Forward scattering is greatest when looking toward the sun. Use `μ = dot(−V,L)`. The [phase functions and source mixture](variants.py#L69-L99) use the normalized [Henyey–Greenstein function, 1941, Eq. 2](https://articles.adsabs.harvard.edu/pdf/1941ApJ....93...70H#page=8) for dust and an unpolarized Rayleigh approximation for gas. [Bruneton's published implementation](https://ebruneton.github.io/precomputed_atmospheric_scattering/atmosphere/functions.glsl.html) describes density profiles, transmission and the scattering integral. Its aerosol phase model differs from the simpler one used here.

```text
P_d = (1 − g²) / [4π (1 + g² − 2gμ)^(3/2)]
P_r = 3(1 + μ²) / (16π)
J_d = ω (ambient + sun P_d)
J_r = ambient + sun P_r
```

* [Kim et al., 2011](https://acp.copernicus.org/articles/11/10733/2011/) report annual mean dust asymmetry 0.752 ± 0.014 and single-scattering albedo 0.944 ± 0.005 at 550 nm over North Africa and the Arabian Peninsula. Use `g = 0.75` and `ω = 0.944`. Carrying them into every channel is an assumption. Their measurements do not calibrate this scene.
* The [molecular scattering wavelength law](https://modis.gsfc.nasa.gov/data/atbd/atbd_mod08.pdf#page=68) motivates `β_r0 = 13 × 10⁻⁶ (550 / λ)⁴` per metre at representative wavelengths 650, 550 and 450 nm. We chose the normalization and 8 km molecular scale height. RGB channels are a coarse spectral proxy. Dust is gray with `β_d0 = β₀ − β_r0,green`. All three tested ranges leave positive dust extinction.
* A 180 m dust scale height deliberately makes shallow stratification testable. This parameter has no site measurement. [Airborne Saharan measurements](https://acp.copernicus.org/articles/18/17655/2018/) show why a single decreasing layer can fail when dust is elevated or structured. Use a local height datum, including the observer altitude, before interpreting this model elsewhere.
* The ambient source (0.27, 0.305, 0.39) is an assumed diffuse radiance. The sun vectors repeat each surface shader's light colors. The sky backdrop stays unchanged. Their absolute units, sky distribution and direct-beam attenuation are uncalibrated. All observations in this study are clear of the solar disk.

**B1.** Keep B's optical thickness, replace its constant `J` by the directional mixture `(β_d0 J_d + β_r0,green J_r) / β₀`. The transmission remains gray. This isolates what the sun-dependent source adds. It cannot reproduce the increasing blue fraction of the molecular path in clearer air.

**C.** Evaluate one or more equal-length cells at their midpoints, from the terrain toward the camera. Each update is exact for a homogeneous cell. Accumulate in this order so airlight from farther away is attenuated by the intervening cells.

```text
height = eye_height − V.y (i + 0.5) ds
dust   = β_d0 exp(−height / 180)
gas    = β_r0 exp(−height / 8000)
b      = dust + gas
J      = (dust J_d + gas J_r) / b
rgb    = exp(−b ds) rgb + (1 − exp(−b ds)) J
```

For zero medium select `clear` and omit the insertion. This avoids undefined ratios. C2 starts with two cells. C4 halves the cell width. C1 evaluates once at the segment midpoint, eliminating the loop. None simulates light shafts, multiple scattering, solar occlusion by terrain, ground bounce, refraction or a changed sky. Extreme dust or very long paths would make these omissions more important.

## How to read the evidence

* **Perceived depth.** [O'Shea, Blackburn and Ono, 1994](https://pubmed.ncbi.nlm.nih.gov/7941367/) found that relative contrast can affect depth judgments. [O'Shea, Govan and Sekuler, 1997](https://doi.org/10.1068/p260599) varied blur and contrast separately. These findings motivate contrast and focus controls. They do not yield metres of perceived distance for these renders. No human observers were tested here.
* **Ray test.** The [floating-point shader test](transport.py) uses two constant patches, RGB (0.08, 0.05, 0.025) and (0.64, 0.41, 0.18), at 2,001 distances from 0 to 10 km every 5 m. Seven directions include horizontal center, horizontal sun and opposite azimuths, a descent of about 120 m, an ascent of about 260 m and slopes of ±10⁻⁶. The sun has elevation about 19.7°, so the horizontal sunward ray is off axis. The five level or nearly level directions are correlated. The pooled means are diagnostic summaries.
* **Reference.** A separate float64 integrator calculates exact exponential columns to each sample and integrates `T(s) [dust(s) J_d + gas(s) J_r]` by 256 midpoint samples. This differs from the shader's constant-cell update. Doubling from 128 changes the reference by at most 0.00000208 linear units on the ray set and 0.00000751 on the terrain across all ranges. The comparison tests numerical agreement under shared assumptions. It cannot validate those assumptions against nature.
* **Terrain color.** On a fixed eight-pixel grid starting at (4,4), [the diagnostic](diagnostics.py) reads unencoded surface RGB and distance, reconstructs the perspective direction and computes reference RGB after the dune display curve. It compares 16,530 terrain samples including 923 far samples with their actual rendered values. Bias is candidate minus reference. Mean absolute error (MAE) averages absolute channel differences. Distance masks for full-frame detail use a separate per-pixel depth readback.
* **Image metrics.** The [measurement code](measure.py) uses display luma `Y = .2126 R + .7152 G + .0722 B`. Detail is half the sum of mean absolute adjacent differences along each axis. Both neighbors must lie in the same region. Compare each region with its own clear value to control for texture and perspective. A ridge edge is a vertical terrain pair whose upper range exceeds 1.3 times the lower range, with lower range at least 200 m. The skyline is a sky pixel directly above terrain. Measure the mean absolute luma jump on each fixed edge set. Clipping counts pixels reaching 255 in any channel. These proxies also respond to aliasing and texture. They cannot by themselves rank realism.
