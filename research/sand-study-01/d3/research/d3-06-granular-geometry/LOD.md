# How much geometry can a grain use?

## Protocol before sampling

Use [Study 01](../../../study.js) with its original seed and retain the first 256 genuine attempts, including their subcell phases and rotations. Isolate each on a level bed at zero. Keep the −0.32 offset, cell width 1.13 and dome formula. Remove bed noise, per-vertex jitter, competing grains, lighting, filtering and focus. Compare to the continuous exposed cap, with the camera looking horizontally along z. These numerical tests probe representation independently of the rendered scene.

1. Sample each footprint at 1×, 2×, 4× and 8× the vertex density along each axis. Evaluate the upper silhouette at 129 uniformly spaced x coordinates over the full projected ellipse. Measure each grain's largest absolute height error and report median and p95 across attempts. Count fully missed exposed caps. Verify interpolation against the tile triangle diagonal.
2. At 32 equal-area interior probes per exposed grain (8 angles and 4 radial bands), compare the continuous upward normal to interpolated vertex central differences. Normalize after interpolation as in the shader. Report median and p95 angular errors in degrees. Include missed grains.
3. Report pixel sensitivity at three projected scales. Prefer the coarsest grid with p95 maximum height error below half a display pixel, a geometric tolerance only. A high normal error still warns about directional glint sensitivity. Count samples and triangle growth separately.
4. Challenge the single-valued assumption with a sphere resting on a plane. Measure the gap lost by filling all space below the upper envelope. This analytic counterexample is separate from the cap distribution.

Reproduce with `python -B "$r/lod.py"` from the D3 folder, using the study's Node runtime and NumPy. The command emits [the measurements](evidence/lod.json) to stdout.

## What the single-grain test measured

The [actual generator](../../../study.js#L89-L108) supplies the marks before stamp competition. For footprint radii a and b in cells and angle θ, the half-width in projection is w = √((a cos θ)² + (b sin θ)²). The highest point at horizontal offset x has normalized depth parameter d = 1 − (x/w)². Its exposed height is max(0, h(0.76√d + 0.24d) − 0.32), where h is the grain's vertical radius in world units. For the sampled mesh, maximize over intersections with horizontal and diagonal edges at each x. Piecewise linear interpolation ensures at least one maximum lies on an edge. The [tile index order](../../../../../src/geometries/PlaneGeometry.js#L89-L95) joins the lower-left and upper-right vertices of each cell when row indices increase downward.

At the origin the study's display scale is (2048/1672) × 5400 / distance pixels per world unit. Use this as a magnification for side profiles. The horizontal test view ignores the pitch, perspective foreshortening and occlusion of the real camera. Values below are geometric sensitivities, separate from frame errors. All 256 continuous caps emerge above zero.

| Refinement per axis | Missed | p95 height error in px at 1100 / 5400 / 10800 | Normal error median / p95 | Full-field triangles | Source textures |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1× | 7 | 2.563 / 0.522 / 0.261 | 15.24° / 42.36° | 11.80 M | 45 MiB |
| 2× | 1 | 1.525 / 0.311 / 0.155 | 6.05° / 28.75° | 47.19 M | 180 MiB |
| 4× | 0 | 0.904 / 0.184 / 0.092 | 1.26° / 18.62° | 188.74 M | 720 MiB |
| 8× | 0 | 0.459 / 0.093 / 0.047 | 0.28° / 10.03° | 754.97 M | 2,880 MiB |

The costs extrapolate the two original four-byte textures and two submitted triangles per grid site, including degenerate borders. They omit CPU copies, render targets, mipmaps and driver costs. Higher-resolution full beds were never allocated. At 8× a single texture would span 18,432 × 20,480 texels, beyond many texture size limits.

**Decision.** The first tested grids below the half-pixel tolerance are 8× near, 2× intermediate and native far. This suggests refining a small visible patch by sampling the cap functions again. Subdividing the existing triangles cannot restore the seven missed grains. At distance, test filtered material and normal statistics before spending geometry on unresolved grains. The p95 normal angle still reaches 10° at 8× near steep rims. This experiment leaves specular filtering, seam stitching and temporal transitions open.

## A shape a heightfield cannot retain

A sphere tangent to a level bed leaves air under its sides. At horizontal offset 0.8R the lower silhouette is R − √(R² − (0.8R)²) = 0.4R above the bed. Using the sample median area-equivalent radius R = 1.424 world units, an opaque solid column under the upper envelope fills a **3.42 / 0.70 / 0.35 px** gap at the same scales. Finer spacing cannot change this topology. A fully buried contact or an obscured side could hide the error. Use closed meshes or analytic intersection tests selectively if open gaps or undercuts are visible. This sphere is a geometric counterexample. The frequency and sizes of such gaps in natural sand remain unknown.
