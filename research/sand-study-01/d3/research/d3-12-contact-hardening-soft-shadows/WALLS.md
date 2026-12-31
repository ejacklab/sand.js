# Does the penumbra grow?

The controlled wall experiment in `walls.py` runs the actual JavaScript scans on small heightfields. A straight one-vertex-wide crest at height H rises from a plane. At horizontal distance d normal to the crest, the receiver height is md. Both axes point along the grid, using +x or −y toward the wall. Heights and distances use cells of 1.13 world units. The solar center travels diagonally, so a ray covers √2 d horizontal cells. The two walls are related by reflection across that diagonal. They test symmetry at this azimuth, with both walls equally oblique to the sun.

## Independent geometry

Let c = cos(e), s = sin(e), z = (H − md)/√2 and r be the angular radius. A ray from the receiver sees the source if d times its upward component exceeds (H − md) times its component toward the wall. The terrain is linear up to the crest and recedes behind it. In a uniform tangent disk this condition cuts a chord. The signed chord distance in disk radii is

    t = (d s − z c) / (tan(r) hypot(z, d c + z s))

The two coefficients in the norm come from the lateral and elevation basis vectors. Reversing wall orientation changes only the sign of the lateral coefficient. Clamp t to [−1, 1] and integrate the visible circular segment as ½ + (asin t + t √(1−t²))/π. This gives half visibility at H₀ = d (m + √2 tan e).

Sweep H around H₀ at d = 4, 16 and 48. Use m = 0 and .08 at the Study elevation and 22°. Double the solar radius separately at the Study elevation on a flat plane. Original and probe have fixed light settings, so they enter only the twelve matching Study cases. Traverse dark to clear and interpolate the first 10%, 50% and 90% crossings. A height width needs both endpoints and at least one sample strictly between 10% and 90%. A hard jump can yield an interpolated distance even when the transition is unresolved. Exclude such distances from error estimates and fail the affected groups. Count drops greater than .05. Compare against the same sampled analytic profile.

For a scale-invariant edge, fixed H₀ gives the equivalent surface width H₀ d √(1+m²) (1/H₉₀ − 1/H₁₀). Treat that conversion as diagnostic for algorithms with a fixed smoothing scale. The independent fixed-height spatial test moves the receiver in whole cells instead.

## Results

| Scan | Resolved height profiles | Median absolute relative width error on resolved cases | Strictly growing groups |
| --- | ---: | ---: | ---: |
| Original | 12/12 | 1614% | 4/4 |
| Seven elevations | 12/12 | 1120% | 4/4 |
| Hard | 0/30 | Unresolved | 0/10 |
| Directional PCSS | 18/30 | 47.5% | 0/10 |
| Center blocker | 30/30 | 3.96% | 10/10 |
| Five slices | 30/30 | 0.206% | 10/10 |
| Adaptive | 30/30 | 0.206% | 10/10 |

No height sweep reversed by more than .05. Both legacy methods **do** widen with distance. For the flat x wall at the Study elevation the analytic height widths are .0384, .1538 and .4613 cells. The seven-elevation widths are 1.035, 1.969 and 5.206 cells. Its nearest edge is already broad. At d = 48 the original 50% crossing shifts by +2.638 height cells and the probe by +.301. Intermediate elevations reduce the long midtone plateau caused by the two endpoints.

The center scan passes the median screen but misses 13% of the width at 22°. A single solar meridian misses the lateral component. On a flat wall at the Study elevation the analytic equivalent surface widths are .133, .530 and 1.591 cells. Doubling the angular radius approximately doubles the height widths. The center result at d = 48 with the larger radius reaches only .734 versus .923 cells.

Whole-cell sampling hides this behavior. At d = 4 and 16 even the sampled analytic spatial profile gives an interpolated 1.6 cells with only one interior value. At nominal d = 96 the sampled analytic spatial width is 3.310, center 2.384, adaptive 3.196 and five slices 3.293 cells. At receiver distance 97 the center envelope picks nearby ground over the distant crest and reports full light where the disk gives .764. Adaptive recovers .769 there but at distance 98 already reports 1 against .965. This is a measured failure of selective refinement to cover every tail. At this same nominal separation the probe width is 35.812 cells. These measurements concern raw visibility. No perceptual claim follows from them alone.
