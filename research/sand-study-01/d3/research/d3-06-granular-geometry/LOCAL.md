# Does refining the actual near view help?

After the isolated profile check, compare 1× Study 01 with 2× and 4× local grids on the same seeded marks. At each density, contrast triangular interpolation with re-evaluating caps on the finer lattice. A finer grid alone may amplify triangle edges. Check the same 720 × 360 center, display mean, horizontal RMS, clipping and visible lattice. Require an exact near-view replay at 1×. Use the main protocol's image guards and keep failed trials.

## Method

Run from the D3 directory after the original and Mixed distance sweeps with the same output path and Python environment.

```sh
python -B "$r/local.py" .runs/grain/local .runs/grain/final/original_83704216/near.png
```

[local.py](local.py) runs seven fresh near-view scripts through the same SRR draw checker. Each keeps the original 2304 × 2560 samples and 11,796,480 submitted triangles. The 2× and 4× tests spend those samples on a smaller rectangle centered at original grid point (1152,1504), z ≈ −0.48. All measurements use only the central 720 × 360 screen pixels, far from the cropped bed boundary. The near-only camera setup reproduces every pixel of the published-seed near replay at 1×. All shots keep seed 83704216, field of view, pitch, 1100 eye distance, center focus, 2048 × 1152 resolution, material and sun.

- **linear** interpolates the final winning heights and two mineral channels over the original triangles. It keeps the piecewise-planar shape, while central differences use the new finer step. This changes the shading even without recovering a single missing grain.
- **caps** interpolates the initial rough bed and mineral channels, then samples each original cap and assigns its original two mineral values where it wins. New samples have no added jitter. All original vertex heights and mineral channels, including their jitter, override the fine grid at coincident coordinates. The full native generation still runs and consumes the original random draws. The two methods can change the surface owner and interpolated color between samples.
- Each subcell phase computes its own horizon with one **original** diagonal cell between taps. AO distances are unchanged in world units. The same surface shaders infer normals from the actual new spacing. This controls tap distances but may miss fine blockers. Cropping also removes distant blockers beyond the local field. This is a static detail diagnostic, without tile stitching or a streaming budget.

## Results

![Near-view native, interpolated and re-evaluated cap patches](evidence/local.webp)

Native 312 × 180 crops begin at (664,486) and (1072,486). At right a separate 104 × 60 crop starting at (972,546) is enlarged 3× by nearest neighbor. The [record](evidence/local.json) includes PNG digests and measurements. All seven frames had zero clipped center pixels.

| Grid | Center luma | Horizontal RMS | RGB MAE vs native | vs equal-grid linear |
| --- | ---: | ---: | ---: | ---: |
| Native | 109.60 | 6.00 | 0 | — |
| Linear 2× | 109.73 | 6.88 | 4.65 | — |
| Caps 2× | 107.92 | 7.86 | 8.25 | 6.41 |
| Linear 4× | 109.53 | 7.72 | 6.85 | — |
| Caps 4× | 107.07 | 9.19 | 10.69 | 8.44 |

At 4× the re-evaluated surface separates overlapping crowns more clearly, especially the pale grains in the enlarged center. Their repeated round profiles are also easier to see. Pure subdivision leaves softer transitions between grains and introduces hard shading changes along triangular facets. The 2× linear treatment stays inside the original RMS guard. The 4× linear and both re-evaluated patches exceed it. Re-evaluation raises RMS by 31% and 53% relative to native. That change warrants a separate filtering and shape test before switching levels. It does not establish higher realism. The single seed, fixed-width normal stencil in texels and absent fine jitter limit extrapolation. No frame-time savings follow from this fixed-count test.

## Follow-up for repeated roundness

The 2× and 4× cap trials brought out similarly rounded crowns. Apply the [Mixed treatment](variants.py) at native and 2× density. Require the same Mixed hash bits and plane cuts at both sampling lattices and keep chips rounded. Recheck native Mixed against its main replay. Compare 2× Mixed against both native Mixed and rounded 2×. Keep the original center mean, detail and clipping flags.

The fine loop uses the native Mixed function's cut flag, basis rotation, three plane heights and cap formula in the same invocation. Both lattices skip cuts on shell chips. Original-grid winners overwrite aligned fine vertices as above. Both native and refined generation ended at RNG state 845018504. The near-only Mixed control reproduced the main Mixed frame pixel-for-pixel.

| Grid | Center luma | Horizontal RMS | RGB MAE vs native rounded | vs native Mixed | vs rounded 2× |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mixed native | 111.82 | 5.89 | 4.55 | 0 | — |
| Mixed 2× | 110.12 | 7.83 | 10.48 | 8.76 | 4.90 |

The pale grain in the right inset has a flatter crown in Mixed 2× than in rounded 2×. Several other domes remain similar, including the large one in the left column. Mean and clipping remain inside the study guards. The 2× Mixed RMS is within 1% of rounded 2×, but **33% above native Mixed** and 30% above the original native frame. Faceting some larger grains changes their appearance without resolving that detail discontinuity. Hold an automatic LOD switch.
