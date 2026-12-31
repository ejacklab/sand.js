# How light reaches a shaded grain

A bright edge could come from a reflection on the grain, sunlight entering another face of that grain, a nearby illuminated grain, or the sky. A still photograph alone cannot separate these paths. This study isolates **internal attenuation**, **one diffuse exchange** and **repeated diffuse exchange**. The equations below describe physical checks for the approximations.

## Measurements and photographs

The table uses the archived data records for [ordinary quartz](https://github.com/polyanskiy/refractiveindex.info-database/blob/e6d15e364f70de1cad8a96a20f75689f2fba8b21/database/data/main/SiO2/nk/Ghosh-o.yml), [distilled water at 20 °C](https://github.com/polyanskiy/refractiveindex.info-database/blob/e6d15e364f70de1cad8a96a20f75689f2fba8b21/database/data/main/H2O/nk/Daimon-20.0C.yml) and [magnetite](https://github.com/polyanskiy/refractiveindex.info-database/blob/e6d15e364f70de1cad8a96a20f75689f2fba8b21/database/data/main/Fe3O4/nk/Querry.yml). I inspected the records, evaluated the first two fits and read the extinction index k directly from the third. The original sources are [Ghosh (1999)](https://doi.org/10.1016/S0030-4018(99)00091-7), [Daimon and Masumura (2007)](https://doi.org/10.1364/AO.46.003811) and [Querry (1985), CRDC-CR-85034](https://apps.dtic.mil/sti/citations/ADA158623).

| Wavelength | Quartz n | Water n | Air–quartz R | Water–quartz R | Magnetite k | Magnetite intensity decay length |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 450 nm | 1.55248 | 1.33961 | 4.685% | 0.542% | 0.032 | 1.119 µm |
| 550 nm | 1.54595 | 1.33468 | 4.598% | 0.538% | 0.105 | 0.417 µm |
| 650 nm | 1.54205 | 1.33167 | 4.547% | 0.536% | 0.138 | 0.375 µm |

To reproduce, take λ in micrometers. For each formula 2 record, read coefficients as a constant a and pairs (b,c). Compute n² = 1 + a + Σ bλ²/(λ² − c). At normal incidence the reflected fraction for two lossless materials is R = ((n₁ − n₂)/(n₁ + n₂))² with air n ≈ 1. For magnetite the intensity remaining after distance d inside a homogeneous solid is exp(−4πkd/λ), giving a decay length λ/(4πk). R and the lengths are derived quantities.

- **Dry quartz-rich bed.** Even a transparent particle can redirect light by reflection and refraction at many pore boundaries. Quartz's real index alone supplies no absorption coefficient. Inclusions, coatings and fractures can dominate attenuation. Larger grains tend to support longer paths per crossing. Smaller grains can present more boundaries per unit depth at comparable packing.
- **Water-filled pores.** At 550 nm the normal reflected fraction at the quartz boundary drops by about 8.5×. More light can penetrate before returning, with more opportunities for absorption. A separate water surface can produce glare and trap returning rays by total internal reflection. Partial wetting changes which interfaces exist. Multiplying all RGB by the interface ratio would predict the wrong quantity.
- **Dark mineral grains.** In the magnetite example a 10 µm straight internal path at 550 nm leaves less than 4 × 10⁻¹¹ of the entered intensity. A whole-grain glow would be implausible there. Surface reflection can still be strong. Mixed volcanic sands need their own optical data.

For an aggregate measurement, [Module 02's source notes](../d3-02-pbr/OPTICS.md) report that [Voss et al., Fig. 11](https://web3.physics.miami.edu/~voss/ken/RefPapers/037_VCMZ_AO_2000.pdf#page=9) found dry construction sand at 658 nm and 65° incidence had reflectance factors of roughly 0.32 at nadir and 0.90 at the specular peak. These values come from the earlier study. The paper host was inaccessible during this run. Angular variation in the whole bed cannot calibrate a diffuse bounce coefficient.

I rechecked the [Pescadero photographs and sieve records from Module 06](https://github.com/ejacklab/sand.js/blob/4a8f0f0ded6fea0f35dbe3e9bf0fc1119b35ac70/research/sand-study-01/d3/research/d3-06-granular-geometry/SOURCES.md). In [0202](https://github.com/DigitalGrainSize/pyDGS/blob/0987382a5237218379d1878d2b54eaaaac85ca87/data/IMG_0202.JPG), 1000–1400 µm, the center has a pale sliver above a much darker gap. In [0229](https://github.com/DigitalGrainSize/pyDGS/blob/0987382a5237218379d1878d2b54eaaaac85ca87/data/IMG_0229.JPG), 180–250 µm, adjacent pale, amber and dark grains retain sharply different brightness. The finer 0249 and 0254 fractions make individual faces harder to distinguish. Preserve the local differences and dark gaps in review. The images do not establish mineral identity, translucency, moisture or the exposure needed to match Study 01.

## Three transport mechanisms

### Inside one grain

For a straight chord of length d, an idealized contribution scales with (1 − R_entry) exp(−σₐ d) (1 − R_exit). This is survival under absorption. Actual paths bend according to Snell's law, and an internal ray can reflect repeatedly before escape. If there are scattering inclusions, the unscattered beam instead decays with σₐ + σₛ. Recovering redirected light requires a scattering model. A grain label can constrain a local transmission approximation to its own surface. It cannot reconstruct a missing underside or a refracted path. A label shared by disconnected exposed fragments also requires care.

A subsurface reflectance distribution describes light entering and leaving at distinct surface points. The [pbrt beam diffusion implementation](https://github.com/mmp/pbrt-v4/blob/b606ad9939ba076952c99e3a1a3e0a5d10f37fd9/src/pbrt/bssrdf.cpp#L26-L124) tabulates single and multiple scattering separately. Diffusion is most credible after many changes of direction in an optically thick medium. A nearly transparent backlit crystal with a few well-defined interfaces is a weak fit. Blurring across a whole bank can erase the very dark gaps that constrain the image.

### Between visible faces

For two small diffuse patches, the fraction of power leaving i that reaches j is approximately

```text
Fij = visibility × max(0, ni·u) × max(0, −nj·u) × area_j / (π r²)
```

Here u points from i to j and r is their separation. Integrate over both patches for close neighbors. Facing slopes matter, a blocker zeros the direct path and the donor spectrum colors the receiver. The [four-tap probe](../../modules/d3_07_granular_scattering.py) compares nearby baked solar weights with the local weight. It can fill a shadow across a ridge and cannot distinguish a dark donor from a pale donor with equal illumination. A local visibility test and facing weights can handle much of this at heightfield resolution. Subcell barriers, overhangs, buried grains and off-grid paths remain uncertain.

### More than one exchange

Following [Goral et al., Modeling the Interaction of Light Between Diffuse Surfaces (1984)](https://doi.org/10.1145/800031.808601), distribute each bounce's outgoing power through form factors, then multiply by each receiver's diffuse reflectance. Start from direct reflected power. Accumulate each new order once. Check that each donor distributes at most its available power, that area_i Fij = area_j Fji for reciprocal patches, and that open directions can lose energy. Renormalizing a sparse neighborhood to return all light can create a glowing cavity. A valid two-edge path can illuminate a receiver hidden from the initial donor. Test leakage separately on a sealed barrier.

Repeated exchange is most promising in pale, enclosed crevices. It decays quickly with low reflectance or open escape paths. Cache geometric coupling for static beds and recompute direct input for a moving sun. Displacement invalidates affected visibility. A full alternative would trace closed refracting grains with measured absorption and many paths per pixel. See [Kimmel and Baranoski's sand model](https://www.npsg.uwaterloo.ca/resources/docs/opex2007.pdf) via Module 02 and [pbrt's path throughput update](https://github.com/mmp/pbrt-v4/blob/b606ad9939ba076952c99e3a1a3e0a5d10f37fd9/src/pbrt/cpu/integrators.cpp#L628-L759). A diffuse reference can test external exchange without validating this internal physics.

## Energy and color limits

The [study](../../../study.js#L212-L227) uses artistic RGB gains and graded visibility. Some gains exceed one. They cannot serve directly as passive reflectances. Budget a bounded fraction of direct diffuse power for redistribution, account for losses and keep glints and PBR highlights out of the diffuse source. Ambient occlusion and sky fill already alter gap brightness. Applying either again to a path with explicit visibility can count the same obstruction twice. Keep air scattering separate from illumination in the bed and compare linear contributions before clipping, focus blur and tone mapping.

The three wavelengths illustrate dispersion and absorption. Camera RGB integrates broad overlapping bands. Assigning these wavelengths to display channels would ignore the illuminant, sensor and color transform. Without a mineral map, physical scene scale or calibrated spectral captures, material sweeps test sensitivity. A brighter shadow alone establishes neither color accuracy nor a correct light path.
