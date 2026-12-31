# D3-07 · Three transport experiments

[transport.js](transport.js) runs during terrain preparation. Each grid vertex represents a patch of equal projected area. The owner field records the winning exposed mark from the height generator, with zero for the bed. A label says nothing about the hidden underside, neighboring pores or mineral chemistry. Shell chips with their own labels also participate. Atmospheric transport is outside this model.

## A shared debit

Let **S** be the original direct diffuse RGB evaluated at a vertex. Use the Study 01 centered normal with clamped neighbors at grid boundaries, normalized direction toward the sun, and mineral channels decoded from bytes. In shader notation,

```
S = base * sun * (mat.a / .38) * (.069 + 1.04 * max(0, dot(N,L))) * mat.b
```

The output is an RGBA float grid of incoming RGB **I** and the scalar fraction **f** spent on outgoing paths. For strength s in [0,1] the intended update is **rgb + s (I − f S)**. The original sky, glint and sparkle terms do not fund any transfer. Local occlusion already enters S. Reapplying it at every arrival would suppress the quantity being estimated. Varying L alone rotates the cosine response. For a physical relight, regenerate the incident visibility field as well.

For an edge of weight w, remove w times the source and deliver that amount times a channel-wise survival factor in [0,1]. Unspent source stays put. Paths leaving the grid are omitted. The sum of S across equal-area grid samples therefore cannot increase in any channel, apart from floating-point error. This bound concerns the **discrete transport stage**. Graded sunlight and the original diffuse term have no absolute radiometric calibration. Interpolation of attributes and evaluation of nonlinear terms per fragment can break exact agreement with the vertex budget. Screen pixels also have different projected areas, exposure, clipping and blur.

## Inside · Attenuated transfer within a grain

Each non-bed source offers one eighth of its partition to each surrounding vertex with the same positive owner. A diagonal requires at least one matching axial bridge to avoid jumping a corner between disconnected patches. A fraction exp(−σ d) survives in each channel, for straight three-dimensional site distance d divided by grid spacing. Missing paths leave their share at the source. Larger grains have more eligible sites. A single-vertex crown cannot transmit.

This is a short-range approximation to lateral subsurface redistribution. The path length estimates a chord between exposed samples. It does not trace refraction, measure true thickness or establish that the entire chord lies inside a grain. The same-label mask can truncate transport where neighboring grains cover a continuous subsurface.

## Bounce · Visible diffuse exchange

Different owners can exchange light, including bed to grain. The stencil has four axial sites two cells away, four diagonals with two-cell components, and four axial sites three cells away. One-cell steps have no intervening samples to test. Both endpoint normals must face the segment. Any interior lattice vertex at or above the segment blocks it. This catches a ridge exactly on a tested path. A diagonal can still miss relief between samples or an off-axis occluder.

Use the differential Lambertian form factor **w = cos θ₁ cos θ₂ / (π d²)** for unit patch area in grid units, with positive cosines toward one another. The receiver keeps **ρ min(1, base / 2)** per channel. Halving the original artistic base color maps most values below one before clamping. This makes bright and warm mineral colors matter at both ends. The total weight cannot exceed (4/4 + 4/8 + 4/9) / π ≈ 0.619, even before accounting for orientation, blockers and missing neighbors. There is no per-site renormalization to force a visible fill. Flat coplanar sites exchange nothing.

This sparse approximation ignores slope-dependent patch area, finite-patch integration, long-range exchange and most azimuths. A lower return can reflect missing paths. The heightfield cannot describe light below the top envelope.

## Walk · Three exchanges

Start with the same bounce. At each of the next two passes, apply the same edge operator only to the preceding arrivals. Keep the unspent part of those arrivals at the current vertex. Deposit the entire last arrival. Two RGB buffers isolate successive passes, so a traversal cannot reuse freshly written energy. Light can return to the original sender, with a loss at each hit. Summing three full independent bounce images would spend the same energy repeatedly. This is a deterministic truncated surface walk, with no volumetric diffusion through hidden grain contacts.

## Controlled material proxies

| Material | Inside partition | Effective RGB attenuation per cell | Diffuse return ρ |
| --- | ---: | --- | ---: |
| dry | 0.24 | 0.20, 0.34, 0.54 | 0.85 |
| wet | 0.32 | 0.16, 0.28, 0.46 | 0.60 |
| quartz | 0.42 | 0.06, 0.07, 0.09 | 0.94 |
| dark | 0.10 | 0.90, 1.10, 1.30 | 0.30 |

These are chosen sensitivity cases. Wet tests greater internal coupling and lower diffuse escape. Quartz tests nearly neutral, weak absorption. Dark tests strong loss and low return. The scenarios leave incident direct light and sampled mineral colors fixed to isolate redistribution. They cannot predict total wet darkening, the response of a water film, or a particular beach spectrum. Changing grid resolution while keeping these coefficients fixed changes the implied physical attenuation length.

## Cost and invalidation

For N sites, emitted RGBA uses 16N bytes and centered normals 12N. Walk adds two RGB grids totaling 24N bytes. These counts exclude the 4N-byte owner input, existing height and tint arrays, runtime overhead and any GPU copies. Inside tests at most 8N candidates, bounce 12N and walk 36N. Zero-power sites can be skipped. Stamp count affects labels and the number of surviving edges even with fixed grid dimensions. Rebuild after changes to geometry, labels, tint, light, mode or material. Camera and strength changes can reuse the result.

## Dense · One exchange with triangle visibility

The [refinement](dense.js) visits every integer offset (x,z) satisfying 0 < x² + z² ≤ 10. There are 36. For each offset precompute the interior parameters t where x t, z t or (x+z)t crosses an integer. These are the edges of the [indexed tile](../../../study.js#L175-L208). Ignore a family parallel to the path. Evaluate the terrain at each crossing by barycentric interpolation. The straight segment must clear that height by more than 10⁻⁷ world units. Between crossings both are linear. Adjacent vertices joined by a mesh edge have no interior crossing. This permits transfer along a touching edge if smoothed vertex normals face each other. Exact grazing at an interior crossing is rejected. These contact conventions remain approximations.

Use the Bounce form factor and receiver color. If the weights sum above .8, scale them all by .8 divided by their sum. Debit their resulting sum. The cap reserves at least one fifth of the original diffuse term and can break reciprocity. The threshold is a design choice. The two-grain reference has smaller row sums. We did not calibrate it on a real cavity.

## Controlled tests

[bench.js](bench.js) gives a single lit vertex alpha 97, all others zero, AO 255, tone 180 and warmth 128 except for a color sweep. With step one and light (±.8,.6,0), compare three arrangements across four material cases. All probes share the identical input within each comparison.

- A source and neighbor share an ID in a five-site section. Vary their elevation difference from zero to two. Divide received RGB by the available debit to isolate attenuation. For dry red this falls from exp(−.20) ≈ .819 to exp(−.20√5) ≈ .639.
- In an eight-site valley compare donor x=2 and receiver x=5. The open profile is [3, 2, 1, 0, 0, 1, 2, 3]. The blocked profile is [3, 3.5, 1, 1.5, 0, 1, 2, 3]. Raising x=1 and x=3 equally preserves the donor slope. At unit spacing the unnormalized endpoint normals stay (2,2,0) and (−2,2,0). The segment stays at height 1, so the wall clears it by .5. Rotate the light holding the mask fixed. The probe sees the same alpha in both directions. Its receiver red stays .12969. Dense drops from .03906 to .00245 when the source turns away. With positive x light, changing only the donor warmth byte from 0 to 255 changes Dense arrival from (.03396,.01317,.00462) to (.04411,.00855,.00156). The probe ignores donor color.
- A 5 × 5 saddle joins (1,1) and (3,3) at height one. The intermediate grid vertex at (2,2) lies at zero, but the edge between (1,2) and (2,1) reaches two. The line is blocked. This case separates vertex sampling from triangle visibility.

The [139 rows](evidence/bench.json) cover 4 modes × 4 materials × 4 scenes × 2 directions, eight donor-color and three extra path-length cases. Totals sum all arrivals plus residual source, divided by input in each channel. The probe field gives only the additional receiver term. No donor debit exists in that shader.

[cap.py](cap.py) is a separate plan view of a masked dome. Use the original normalized dome law without jitter, a unit grid and a 17 × 17 field. Fix tint at (175,140,255), alpha 97 on the lit side. Backlight is (−.96,.28,0), with the negative-x flank lit and the positive-x flank toward a hypothetical observer. Reverse both direction and mask for front light. Render RGB as √(C/(1+C)), enlarge each site tenfold. Compare the fraction of input delivered to all masked sites. This top view isolates spatial transfer. It cannot predict a refracted silhouette seen from the side.
