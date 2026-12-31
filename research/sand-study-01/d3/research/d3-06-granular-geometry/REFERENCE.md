# Does the close view have a preferred direction?

**Yes.** The original near render has stronger directional texture than all four [sieved sand photographs](SOURCES.md) at both tested spacings by median anisotropy. At the finer spacing, 73% of its gradient energy lies along screen y, compared with 44–46% in the photographs. This means brightness changes faster moving vertically than horizontally in the render. It does not identify a preferred grain axis in the bed.

| Center field | Anisotropy at ±1 px, median [range] | At ±3 px, median [range] | Median y share, ±1 / ±3 |
| --- | ---: | ---: | ---: |
| 0202 | 0.193 [0.109–0.355] | 0.231 [0.055–0.329] | 0.440 / 0.453 |
| 0229 | 0.097 [0.050–0.178] | 0.064 [0.011–0.130] | 0.460 / 0.473 |
| 0249 | 0.116 [0.077–0.158] | 0.057 [0.032–0.082] | 0.444 / 0.482 |
| 0254 | 0.108 [0.093–0.136] | 0.027 [0.005–0.053] | 0.448 / 0.497 |
| Original, seed 83704216, distance 1100 | 0.479 [0.421–0.556] | 0.346 [0.317–0.412] | 0.733 / 0.653 |

At ±1 px the tile ranges are disjoint. At ±3 px the coarsest fraction overlaps the render. The 180-pixel tile spans only about two labeled median grain widths in 0202, giving individual edges considerable influence. These are eight neighboring tiles per image, without independent replicate beds.

## Measurement

Within each frame take the central 720 × 360 pixels and divide into four columns and two rows of 180 × 180 squares. This uses a wider window than the visual samples in SOURCES.md. Keep native pixels, with no rectification or rescaling. Convert display RGB to luma using weights 0.2126, 0.7152, 0.0722. At offsets of one and three pixels take centered differences along x and y on the common interior of each tile. Let X and Y be the mean squared differences by axis and C their mean product.

- Anisotropy = √((X − Y)² + 4C²) / (X + Y), the normalized eigenvalue gap of the gradient second-moment matrix. Zero means balanced gradient energy with no cross term. One means all gradients are parallel or antiparallel.
- Y share = Y / (X + Y). Both statistics cancel a constant brightness offset and uniform contrast scaling.

The near camera looks across the surface at a low angle. Foreshortening compresses the image along y, and grazing sun, terrain, filtering and focus also affect brightness changes. Photograph angle, light, JPEG artifacts and grain sizes in pixels differ. The statistic is dimensionless but sensitive to scale. A matched-angle photograph would help distinguish projection from grain placement. This post hoc diagnostic uses only the original geometry. No candidate was selected or tuned against it.

## Replay

After rendering the original near sweep, run from the D3 folder. Keep photographs outside the checkout.

```sh
set -eu
r=research/d3-06-granular-geometry
photos=$(mktemp -d)
base=https://raw.githubusercontent.com/DigitalGrainSize/pyDGS/0987382a5237218379d1878d2b54eaaaac85ca87/data
for n in 0202 0229 0249 0254; do
    curl -fsSL "$base/IMG_$n.JPG" -o "$photos/IMG_$n.JPG"
done
python -B "$r/reference.py" "$photos" .runs/grain/final/original_83704216/near.png > "$photos/result.json"
diff -u "$r/evidence/reference.json" "$photos/result.json"
```

[The script](reference.py) checks each photograph's SHA-256 and all image dimensions. It tests a directional ramp, a rotationally symmetric bowl and a 90° rotation with a contrast and brightness change. [Recorded data](evidence/reference.json) include all five file hashes, half-open crop bounds, anisotropy values in row-major order and tile medians. Different PNG encoders or graphics drivers can change the render hash. Check pixel data before interpreting a discrepancy.
