# How the reflections were made

## Start with the material

1. **Exposed damp grains.** Water in pores changes scattering and can darken sand while a directional sheen increases. Voss, Chapin, Monti and Zhang measured dry and wet reflectance at normal and oblique illumination in [Applied Optics, figure 11](https://web3.physics.miami.edu/~voss/ken/RefPapers/037_VCMZ_AO_2000.pdf). Their sample does not establish universal RGB factors. Preserve sand geometry and existing glints. For a discontinuous film, a rough local reflection lobe driven by grain normals is more appropriate than one image mirrored across the entire beach. This study changes only the damp base around the pool. It does not fit a grain BRDF.
2. **Standing shallow water.** A continuous, nearly horizontal interface can return an image of the nearby bank. The law of reflection fixes the direction. Dielectric Fresnel controls how much of that image contributes. Transmission carries the visible bed. A projected mirror is especially useful for nearby relief that a distant environment cannot place.
3. **Broken or steep surfaces.** A filtered planar image can approximate mild unresolved variation. Strong waves, separate tilted puddles and overhangs invalidate one plane. Screen-space rays can recover some dynamic local detail but lose hidden or offscreen geometry. Use an environment fallback or intersect the scene when that missing information matters. See [McGuire and Mara, 2014](https://jcgt.org/published/0003/04/04/paper.pdf). These alternatives were screened conceptually. Screen-space tracing was excluded from the three trials because the occluding lip hides precisely the bank this test needs.

## Controls

The [original study](../../../study.js) builds 2304 × 2560 elevations and material data using seed 83704216. The [existing module](../../modules/d3_03_planar_reflection.py) draws an inverted view above y = −55 using a 1515 × 852 target, discards submerged sand, then draws a 600 × 440 rectangle centered at (−400, −55, −400). Its depth-tested plane preserves the bank but replaces the entire submerged bed with constant color. It uses a uniform clear sky and the approximation 0.02 + 0.98(1 − c)⁵. The old reflection-off control sets its weight to zero while retaining the plane. [Direct validation](original.py) renders these original pool shaders on two triangles with depth testing.

The new control uses the identical rectangle and elevation. [Terrain capture](terrain.py) adds a world-position attachment. The [water pass](water.glsl) intersects the eye ray with the horizontal level. If the bed is above the plane or the intersection misses the rectangle, there is no pool reflection. Vertically exposed grains within nine scene units receive a smooth damp transition, fading near the rectangle perimeter. At full wetness the bed retains 58% of its linear color. The observed water footprint stayed more than 81 scene units from any artificial boundary. The damp fringe is a height proxy and can include isolated low spots.

For submerged grains let L be the sight-line distance between the surface intersection and the visible bed. Blend the attenuated bed into the module's deep color with transmission exp(−kL), where k = (0.025, 0.016, 0.012) per scene unit. The exponential comes from [homogeneous transmittance](https://www.pbr-book.org/4ed/Volume_Scattering/Transmittance). The coefficients and deep color are illustrative. The study has no meter calibration. Rays go straight to the bed, so apparent depth, refracted displacement, light entering the pool and multiple scattering remain approximate. There are no caustics, ripples or fluid simulation.

All three candidates replace only the reflection term. Decode Study 01 RGB as RGB² / 0.45 and combine radiances as (1 − F) bed + F reflected. Encode with the original square root. Water carries the plane's focus depth. The shared focus pass still blurs across boundaries and does not focus the reflected virtual image at its own distance.

## Angle check

With c the cosine of incidence relative to the upward normal and n = 1.333, the transmitted cosine is t = √(1 − (1 − c²)/n²). Average the squared polarization coefficients (c − nt)/(c + nt) and (nc − t)/(nc + t) for F. Air is approximated by index 1. See [Physically Based Rendering, specular reflection and transmission](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission). The shader test compares 1,025 cosines with the independent angle form. F rises from about 2.04% at normal incidence to 100% at grazing incidence.

| View | F range over water | Mean F | Mean absolute error of old approximation |
| --- | ---: | ---: | ---: |
| 14.5° | 23.65–24.18% | 23.99% | 3.27 percentage points |
| 23.6° | 10.50–11.27% | 10.94% | 0.11 percentage points |
| 40.5° | 3.50–3.81% | 3.67% | 0.87 percentage points |

A high Fresnel weight can still return a dark wall. Screen coverage also drops sharply when the foreground lip occludes water at low angles.

## Three independent implementations

**A · Distant environment.** Use the same constant sky seen by an unobstructed mirror. Three decodes the clear color 0x97a4ad to the linear target, stored here as bytes (79, 95, 107). This is the uniform limit of environment lookup. It needs no local draw and cannot represent bank occlusion or parallax. [Finch, GPU Gems chapter 1](https://developer.nvidia.com/gpugems/gpugems/part-i-natural-effects/chapter-1-effective-water-simulation-physical-models) discusses environment distance and projective alternatives. A directional cubemap was unnecessary for this uniform sky.

**B · Planar camera.** Reflect the eye and target across the water level, reverse camera up and keep the perspective projection. Mirror-image x is reversed at the plane. A point displaced from it must be projected from the reflected camera. Clip below the level during terrain shading. This is the study-specific version of [Three's reflector technique](https://threejs.org/docs/pages/Reflector.html). The main and reflected views share lighting and the same seeded terrain. The lookup interpolates the original encoded target before decoding. A half-size image can mix a narrow bank with clear sky.

**B1** projects the four pool corners, floors the lower bounds, ceils the upper bounds and adds two pixels on each side. Draw with a full-resolution viewport shifted by the negative origin inside that smaller target. Subtract the origin for the final integer lookup. This keeps the full pixel grid while reducing attachment area. Geometry submission is unchanged. Only validated for a wholly visible rectangle and a smooth single lookup. A larger filter needs extra guard space. Some unused mirror pixels differed by up to 176 encoded levels at raster edges. The maximum on sampled water was one. Recompute the window when the camera changes.

**C · Filtered planar.** A distribution of microscopic slopes spreads outgoing reflection directions. See [Microfacet theory](https://pbr-book.org/4ed/Reflection_Models/Roughness_Using_Microfacet_Theory). This screen-space approximation averages decoded radiance with Gaussian weights out to three sigma. It does not integrate a physical slope distribution or account for distance-dependent blur. Broad C uses 19 × 19 taps and C1 uses 7 × 7. The full-sized comparisons double sigma and radius to match projected extent. At contact, kernel support can include sky from outside the visible water. C2 samples texel centers, skips taps whose corresponding eye hit is above water and normalizes the remaining weights. It falls back to one smooth lookup when no sample survives. This heuristic can bias reflections at thin gaps and is view dependent. [Center-only control](snap.py) removes just the rejection line.

## Independent geometry check

[Optical checks](optics.py) reconstruct eye rays from pixel centers and the known camera. A reflected ray starts at the plane, heads upward and crosses grid lines in x, z and x + z. The third family follows the actual terrain triangle diagonals. Height minus ray height is linear between crossings. Locate the first zero and compare hit classification and position with the full mirror. The implementation assumes this camera quadrant and a single-valued heightfield.

| View | Rays | Bank hits | Hit or miss disagreement | p95 hit distance error, scene units | Max projection error, output px | Nearest half-size disagreement |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 14.5° | 1,685 | 1,685 | 0 | 0.00078 | 0.00038 | 2.374% |
| 23.6° | 2,000 | 1,305 | 0 | 0.00077 | 0.00072 | 0.900% |
| 40.5° | 2,000 | 104 | 0 | 0.00076 | 0.00101 | 0.387% |

The ray check samples evenly in row-major order, using every water pixel in the smallest case. Projection error uses all full-size water samples that see the bank. Half-size disagreement uses nearest hit classification over all water samples before interpolation. Geometry and final filtered color answer different questions.
