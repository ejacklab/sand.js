# Controlled radiance tests

## Decision rules before sampling

Isolate RGB storage, bilinear interpolation and averaging in linear units. Compare a double-precision reference to the Study 01 square-root RGBA8 transfer, a fourfold range extension using scale 0.1125, square-root half float, linear half float and linear float32. Use the same 52-tap kernel and deterministic samples on gray ramps, intense ramps, mineral colors, a point in focus and defocused, clustered points, a bright ridge beside a hollow and low-light texture. Apply 0.25×, 1× and 4× input radiance before storage. This is a stress test of headroom. A display exposure after storage could never restore clipped input.

Require finite nonnegative results, monotonic stored ramps, known midpoint and constant-field checks, and a maximum relative RGB L1 error of 0.1% **per fixture and input level** against the 64-bit reference. This engineering budget allows about twice the relative rounding error of normal half floats. It has no perceptual status. Count overflow and positive samples lost to zero separately. Measure retained excess point signal above the same pedestal with a point-free control. Evaluate faster approximations even if they fail. A clipped, twice-encoded or darkened result must fail the numerical controls. Treat exposure proportionality and color shifts independently of overall brightness. No tone operator is being ranked here.

## Matched numerical experiment

[fixtures.py](fixtures.py) evaluates an independent numerical analogue of the [study lens](../../../study.js#L249-L275). It holds depth-derived radius fixed to isolate RGB. The 49 × 49 input and 25 × 25 output share one center texel. Offsets use the actual study ratios 3031/2048 and 1704/1152. The study's spiral rotates at each tap and uses the same deterministic screen coordinates across treatments. Radius is 0.52 in focus and 3.3 for the defocused point, cluster and ridge. The hash and offsets use double precision before candidate coordinate rounding. No GPU interpolation precision, alpha quantization, distortion from a depth discontinuity or driver-specific hash is assumed.

The reference weights four neighbors explicitly with separable tent functions in float64 and then averages all taps. The trials perform two horizontal linear interpolations and one vertical interpolation per lookup in float32. They accumulate 52 samples in float32 before dividing. For square-root storage they square each filtered sample before accumulation and undo the scale at the end. UNORM8 uses nearest rounding and clamps to [0,1]. Binary16 converts back to float32 for filtering. Linear32 is a numerical control, with no assumption that a WebGL device supports hardware filtering of float32 textures.

- Gray and intense ramps use 49 uniformly spaced input levels spanning 0–1 and 0–16. Four saturated synthetic color stripes exercise channel clipping and color mixing.
- The isolated point adds (16,6,1) to a (0.006,0.003,0.001) background. The cluster adds a green and a blue point within two columns. The ridge places (7,2,0.4) beside the same dark background.
- The dim field uses seed 83704216 and one shared random multiplier in [0.05,1) per texel times (0.0008,0.0004,0.00015). Its input chromaticity is constant. Colored flecks in this row indicate a transfer error.

## Results

![Linear-light fixture results at 1× input, viewed after a fixed per-row display transform](evidence/fixtures.webp)

The [records](evidence/fixtures.json) contain **pre-display** measurements. For inspection only, each panel enlarges the output 6× with nearest sampling after applying (x / (1+x))^(1/2.2) per channel. Here x is filtered radiance times a fixed gain per row, 0.1 for intense, 0.2 for minerals, 1,000 for dim and 1 otherwise. No dither or treatment-specific adjustment is used.

| Storage | Cases ≤ 0.1% / 24 | Worst relative RGB L1 | Focused point retained | Defocused retained | Cluster retained |
| --- | ---: | ---: | ---: | ---: | ---: |
| sqrt8, scale 0.45 | 0 | 93.056% | 10.62% | 11.92% | 15.67% |
| wide8, scale 0.1125 | 0 | 72.313% | 30.01% | 33.95% | 38.42% |
| sqrt16, scale 0.45 | 6 | 41.678% | 42.69% | 48.45% | 46.70% |
| linear16 | 24 | 0.02318% | 99.98% | 99.98% | 99.98% |
| linear32 | 24 | 0.000094% | 100.00% | 100.00% | 100.00% |

Relative RGB L1 divides summed absolute channel error by total reference signal. The three signal ratios use 1× input, subtract the method's own filtered flat background and divide total excess RGB by the corresponding reference excess. The same sampling pattern appears on both sides, so these ratios isolate the transfer error. They cannot establish energy conservation of the spiral itself.

**Storage and range.** At 1×, sqrt8 retained 8 of 49 distinct intense ramp levels and wide8 retained 28. The respective decoded ceilings are 2.222 and 8.889. Widening the range increased positive dim texel channels rounded to zero from 17 to 541 out of 7,203. All three float cases kept 49 ramp levels and all dim channels. For mineral stripes the mean sum of absolute differences between pixel RGB fractions fell from 0.223 with sqrt8 to 0.0128 with wide8 and 0.000029 with linear16. These are synthetic chromaticity shifts in RGB proportions, without a claim of perceptual uniformity.

**Filtering.** At 1× sqrt16 stored the cluster with only 0.034% L1 error but delivered 41.678% error after filtering. Interpolating square roots and then squaring loses the weighted variance of the roots at each tap. A halfway mix of 0 and 1 gives 0.25 instead of the linear 0.5. Greater precision alone leaves this loss intact. Linear16 passed all 24 cases. No trial produced invalid values or a reversal under increased input. The worst proportionality error between successive fourfold inputs reached 74.9% for sqrt8 and 67.8% for wide8, against 0.00882% for linear16. Proportionality alone is insufficient. Even sqrt16 scaled proportionally while losing light.

**Fault checks.** The 0.25 constant and midpoint controls passed. On the cluster, forced clipping to 1, an extra power of 1/2.2, halving all channels and averaging roots across the full kernel before squaring gave 63.8%, 417.6%, 50.0% and 73.5% error respectively. All four intentional faults failed the 0.1% test. The last fault differs from the study, which squares at each tap. The selected inputs do not probe binary16 overflow or prove general HDR suitability.

## Reproduce

From the D3 directory with NumPy, Pillow and the private SRR installation, run the command twice to verify checkpoint reuse. Use a fresh directory for an independent calculation.

```sh
python -B research/d3-10-hdr-tone-mapping/fixtures.py .runs/hdr/fixtures
```

Compare the generated JSON and WebP with the checked-in evidence. The script verifies both file digests on replay. The keys include the checker source containing the fixture definitions, Python and package versions. The system under test here is this CPU model, independent of the GPU implementation and its cache.
