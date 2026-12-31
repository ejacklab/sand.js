# What can change the light above this bed?

The [original study](../../../study.js) shades a solid bed. The [Module 01 probe](../../modules/d3_01_volumetric.py) treats unresolved airborne particles as a continuous medium. The three trials in [variants.py](variants.py) isolate three different errors in the same transport calculation. None requires changing the deposited grains, the camera or the sun.

## One scattering event

For each view segment, starting at the surface and moving toward the eye, the model updates linear RGB as

```text
T = exp(−k ∫ ρ ds)
new = T old + (1 − T) ω sun p(μ) visibility T_sun
```

Here `k = 0.0011 × amount` per scene unit and relative density `ρ = 1 − smoothstep(0, 50, y)`. Extinction removes photons from the view beam through both scattering and absorption. The fraction scattered, ω, is implicitly one. The source term assumes constant illumination within each segment. The probe takes incident beam transmission `T_sun = 1`. A dark shaft appears where a ridge blocks that incident light. Extinction toward the camera still acts inside the shadow.

The direction of travel into a particle is `−L` and the outgoing direction is `V`. Thus `μ = dot(−L,V)` and the Henyey–Greenstein phase function is `(1−g²) / [4π(1+g²−2gμ)^(3/2)]`. At the image center μ is about 0.55. Positive `g = 0.35` favors forward scattering. This single camera samples a narrow angular range and cannot establish a particle size distribution or fit g. Holding g fixed avoids confusing a brighter phase response with increased dust.

## A · Integrate extinction exactly within each view segment

Bruneton's optical-length integral simplifies here because the layer is planar. Set `u = clamp(1 − y/50, 0, 1)`. In the transition the density is `3u² − 2u³`. Integrating toward the top gives the vertical column

```text
D(y) = max(−y, 0) + 50 u³ (1 − u/2).
```

For a segment from height a to b with positive vertical direction V.y, its optical depth is `k [D(a) − D(b)] / V.y`. This preserves the mass of the fully dense layer below zero and the thin cap near 50. It adds arithmetic without extra texture reads. Visibility still comes from the midpoint, so a narrow shaft can fall between samples. At y = 0 the midpoint rule already integrates the whole symmetric transition exactly in equal steps. Little visible change there is expected.

## B · Carry the highest blocker along each sun diagonal

At a grid point, a blocker n diagonal cells away casts a shadow up to its height minus `n × 0.29 × cell`. Taking the maximum over n gives a linear-time recurrence derived from the study's existing two surface horizons.

```text
H(x,z) = max(top(x,z), H(x+1,z−1) − 0.29 cell)
```

The boundary holds the local height. The slope uses the rise per x cell along `(1, 0.29, −1)`. At a dust sample compare its height with the nearest stored H using the original ±2 unit soft transition. This reaches past the probe's last check at 120 units and catches intervening ridges. One fetch replaces three per step. A full 2304 × 2560 single-channel float map costs 22.5 MiB per copy, plus generation and upload. Terrain or sun changes invalidate it. The recurrence covers discrete diagonal vertices only. Nearest lookup can staircase, a fixed transition cannot reproduce a finite solar disc, and samples beyond the grid assume open sky.

## C · Attenuate the incident beam

An illuminated sample receives sunlight through the column above it. For this upward sun the distance to the top is `max(50 − y, 0) / L.y`, so `T_sun = exp(−k D(y) / L.y)`. At y = 0 and amount 1, `D = 25` and `L.y ≈ 0.201`, giving about 0.872 transmission. This reduces excess airlight most in deep pockets under low sun. It adds an exponential per step. The surface retains the study's artistic lighting, so the correction applies only to the scattered beam. False visibility from the original three tests remains possible.

## Evidence and scope

- **Inspected implementations.** Pharr, Jakob and Humphreys, [pbrt-v4 phase call](https://github.com/mmp/pbrt-v4/blob/b606ad9939ba076952c99e3a1a3e0a5d10f37fd9/src/pbrt/media.h#L43-L51) and [phase formula](https://github.com/mmp/pbrt-v4/blob/b606ad9939ba076952c99e3a1a3e0a5d10f37fd9/src/pbrt/util/scattering.h#L49-L57) use two outward directions, explaining the opposite cosine sign. Eric Bruneton's [optical length and transmittance](https://github.com/ebruneton/precomputed_atmospheric_scattering/blob/34f14e745cff948f4ca3157d1b62a445ffa7286f/atmosphere/functions.glsl#L275-L321) and [single scattering integrand](https://github.com/ebruneton/precomputed_atmospheric_scattering/blob/34f14e745cff948f4ca3157d1b62a445ffa7286f/atmosphere/functions.glsl#L650-L669) show the two path factors. The cubic column above is a local derivation. The horizon derives directly from [Study 01 lines 118–128](../../../study.js#L118-L128).
- **Literature pointers.** Henyey and Greenstein, [Diffuse radiation in the Galaxy](https://doi.org/10.1086/144246) (1941), introduced the angular model. Di Biagio et al., [Complex refractive indices and single-scattering albedo of global dust aerosols](https://doi.org/10.5194/acp-19-15503-2019) (2019), discuss size, iron content and absorption. Journal access was unavailable here. No measured coefficients were taken from these papers.

These tests concern a thin, static layer of fine dust. Explicit lofted grains would require size, wind and motion evidence. Multiple scattering can fill shadows in thick dust, where the single-event assumption weakens. Neither mechanism can be validated from one clear still. The world-height profile also fills depressions more strongly than high banks even at equal distance above the bed. Treat the numerical comparisons as checks of a specified model, with clear air as the control whenever airborne material is unsupported.
