# From sunlight to a heightfield test

## What the study actually measures

The [Study source](../../../study.js) writes a byte for direct visibility at lines 118–129. At a grid vertex with elevation h, each horizon holds the largest incoming height a after subtracting a vertical decrement per cell diagonal. The next cell receives max(a,h). The two responses are

    .48 clamp(.63 + .82 (h − a_low)) + .52 clamp(.70 + .73 (h − a_high))

Both terms have a nonzero value at grazing contact. Even level ground one step from an equal neighbor receives only .9228 visibility at the Study spacing. The sweeps omit the last column and never propagate it into the preceding column. The new kernels include it and use open boundaries. Raw comparisons include borders in the uniform draw. These are differences from a geometric target, not a claim that the original grade is wrong.

The [pilot](../../modules/d3_12_soft_shadows.py) uses the same two endpoints, linearly varies offsets and gains and blends toward seven samples with half-weight endpoints. The parameter is linear in vertical decrement. It is neither uniform angular measure nor projected disk area. At a single blocker n steps away, a = H − n step k. Increasing n spreads the k thresholds, so both methods can widen a transition. The clamp also smooths over a fixed absolute height, even at contact. With two saturated endpoints one open and one closed, visibility sits near .52. Intermediate taps can steepen or flatten a strip according to which rays clear it. More taps converge to that graded line light.

The next loop (lines 130–155) computes valley and hollow AO, applies a local light multiplier to the already quantized visibility and writes alpha again. The shader (lines 211–227) scales alpha by 1/.38. Direct diffuse is multiplied by AO, sparkle and glint respond to the sun factor, and sky uses its own AO power. The final sun factor can exceed one. Therefore a display strip mixes albedo, orientation, local gain, occlusion, interpolation, tone mapping and focus. Only the recorded float before the first byte is used as geometric response. The diagnostic named sun.png in scratch is the later graded byte.

## Angular calibration

The Study shader uses normalize(1,.29,−1). Each (+1,−1) move travels √2 times the horizontal spacing. Hence e = atan(.29/√2) = 11.58848°. Treating .237 and .352 as tangent decrements gives 9.51347° and 13.97700°, a 4.46353° interval with a slightly high midpoint. The [NASA Sun fact sheet](https://radiojove.gsfc.nasa.gov/education/educationalcd/Posters%26Fliers/FactSheets/SunFactSheet.pdf) gives 1919 arcseconds apparent diameter at 1 AU. Use r = .00465178727 radians radius. The two limb decrements would be .283151 and .296862. The existing range spans 8.37 such diameters.

Assume a distant uniform emitter in a plane tangent to the central ray, with radius T = tan r in unit-distance coordinates. This measures source visibility. It omits directional cosine weighting across the disk, atmospheric scattering and [limb darkening](https://articles.adsabs.harvard.edu/pdf/1994SoPh..153...91N). For chord coordinate t in radii, integrating 2√(1−t²)/π gives

    F(t) = .5 + (asin(t) + t √(1−t²))/π, clamped at ±1.

For a straight wall perpendicular to the projected rays with height H above the receiver origin, distance along the ground x and down-shadow uphill slope m, x(u) = H / (tan(e+u)+m). With q = .6870488261 solving F(q)=.9, take u = atan(q T). The 10–90 width is [x(−u)−x(u)]√(1+m²) when both denominators are positive. Flat width is about .15844 H at this sun. The width tends to zero at contact, grows approximately linearly with distance and angular diameter and expands at grazing incidence. Near tangency a finite shadow may disappear. For oblique walls the lateral component matters. [Controlled derivation and measurements](WALLS.md) use the exact chord for the two mirrored grid walls.

## Three implementations

The [isolated kernels](methods.py) replace one region. Each sees the same original grid. Let N = W H, c = cos e and s = sin e.

**A · Directional PCSS.** [Reeves, Salesin and Cook, 1987](https://graphics.pixar.com/library/ShadowMaps/paper.pdf) filter binary depth tests. A constant PCF footprint cannot follow blocker distance. [Fernando, 2005](https://download.nvidia.com/developer/presentations/2005/SIGGRAPH/PCSS.pdf) searches for nearer blockers, estimates penumbra width under parallel planes and varies the filter radius. The perspective ratio (receiver depth − blocker depth)/blocker depth in [Three.js’s example](https://github.com/mrdoob/three.js/blob/r180/examples/webgl_shadowmap_pcss.html) requires a finite light plane. Here an orthographic gap L gives radius L T.

Use cell units, p=(x−y)/√2, transverse bin x+y, vertical coordinate v=h c−p s, depth p c+h s increasing toward the light. Interpolate along the central grid diagonals into quarter-cell v bins, retaining the nearest surface. Average the positive depth gaps above .75 cell in a 3×3 search. If present, compare 16 spiral disk taps with that bias. This is a deliberately compact CPU adaptation. Front depth loses separate layers. Self-shadow bias can detach contacts, search truncation can miss far blockers, nearest bins can alias and a mixed mean depth can represent no actual blocker. A larger map or hierarchy might help at extra cost. The failure applies to this implementation.

**B · Center envelope.** Carry an extra integer age with the winning horizon. Read x+1 from the preceding row while advancing x in ascending order. Reset when h wins. Horizontal distance D=n√2 step and relative blocker height Z=a−h+D tan e imply

    t = (D s − Z c) / [T (D c + Z s)]
      = (h−a) / [T (D/c + (a−h)s)].

Use F(t). A sufficiently steep drop is clear before division. The hard control uses the sign alone. The largest projected height correctly decides binary central visibility on this diagonal. It need not maximize angular elevation. Another blocker can dominate a limb or a lateral direction. Ties that reset age can cut off tails. This O(N) option assumes a fixed diagonal azimuth.

**C · Five disk slices.** [Snyder and Nowrouzezahrai, 2008](https://www.microsoft.com/en-us/research/publication/fast-soft-self-shadowing-dynamic-height-fields/) use directional horizons and multiscale height information. The Study can restrict work to the small solar cone. Split lateral disk coordinate b into five equal intervals. Weight a slice by F(right)−F(left), evaluate its midpoint at azimuth −π/4+atan(b T/c), and integrate vertical visibility over half-span A=T√(1−b²). Sample the maximum rise/run g at all crossings of integer x, y or x+y. Affine triangles attain their extremal ray clearance at endpoints. Stop when blocked above the upper limb or when even the running horizon clears the global ceiling. Clip g below the lower limb. The slice contributes clamp(.5+.5(s−cg)/(A(c+sg))). This approximates the vertical chord at fixed azimuth. The real projected azimuth varies slightly with vertical offset. Lateral quadrature can miss thin blockers.

A crossing with integer x+y and noninteger x and y falls on the edge from (floor x, ceil y) to (floor x + 1, ceil y − 1). Its array stride is 1−W. A vertical grid line instead uses floor y and stride W. This distinction matters for thin, distant blockers. The five azimuths must stay in the +x, −y quadrant and the top of the disk must stay below zenith. The generator rejects unsupported angles. Each event loop also stops at a finite bound from the grid dimensions.

**Adaptive refinement.** The long full scan and the center tail error motivate running C at partial B vertices and four-neighbor disagreements only. The one-dimensional array test conservatively includes row wraps and field ends. The mask selects 49.68%. The [timing table](evidence/RESULTS.md) measures the saving. The mask can miss a thin penumbra.

**Independent integral.** Following [Cook, Porter and Carpenter, 1984](https://graphics.pixar.com/library/DistributedRayTracing/paper.pdf), trace separate rays to area samples. The [C++ reference](disk.cpp) uses a golden-angle spiral with radial coordinate √((i+.5)/M). It tests ray height at mesh crossings with no lift, explicit finite boundaries and strict penetration. It does not use a winning blocker or chord approximation. It shares the mesh assumption with C. A second [all-triangle implementation](test_disk.py) checks that assumption on tiny fields. The reference costs O(M P L) for P receivers and at most L crossings per ray, with O(P+L) working memory. Testing the full field at 2048 rays would require over 12 billion ray starts.

## Alternatives and interactions

[Adaptive PCF](https://developer.nvidia.com/gpugems/gpugems2/part-ii-shading-lighting-and-shadows/chapter-17-efficient-soft-edged-shadows-using) motivates early classification. An extrema pyramid or finer blocker intervals might accelerate changed suns, but the fixed sun already allows exact central propagation. [Blue-noise ordering](https://perso.liris.cnrs.fr/david.coeurjolly/publication/heitz-19/) redistributes sampling error. [Temporal reconstruction](https://github.com/GPUOpen-Effects/FidelityFX-Denoiser) needs history and safeguards. Neither addresses the measured width error in this deterministic static pass. Reduced precision is risky where a nearly tied blocker changes age. Keep Float64 lines and Float32 output until precision is independently tested.

D3-02 material response and D3-08 glints share the sun term. D3-06 exposes only merged cap tops, so no ray sees undercuts. D3-07 scattering and D3-09 AO can fill or multiply local darkness. D3-11's [valley fill](https://github.com/ejacklab/sand.js/tree/01b3913a9990da91964d88684e4ba12c72c56182/research/sand-study-01/d3/research/d3-11-directional-skylight) targets indirect visibility. Adding any of those changes would confound this question. Only D3-05's existing focus resolve is bypassed in the sharp diagnostic. The original standalone view retains refocusing.
