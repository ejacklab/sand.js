# D3-10 · Keeping sunlight on a grain through defocus

**Use a verified linear RGBA16F intermediate, filter before tone mapping and keep the study exposure at 0 EV.** For this sunset use the existing shoulder at strength **0.75**. At +2 EV use full strength. No new tone operator beat this compromise for the original look. Keep the original byte pipeline available for constrained devices.

**The shipped probe silently rendered to bytes.** The standalone page omits the Three.js half-float constant. Checking for a WebGL extension alone missed this. The [integrated experiment](browser.py) fixes the selection within this directory. The shared module and original page remain unchanged.

[Original frame](../../../Sand-Study-01.png) · [Verified 0.75 frame](evidence/sunset.webp) · [Decisions](PROTOCOL.md) · [Pipeline and science](SOURCES.md) · [Methods](METHOD.md) · [Independent review](REVIEW.md) · [Reproduce](VERIFY.md)

![Native WebGL crops of the bed, failed probe and two verified half-float shoulders](evidence/web.webp)

Read down each column. On the left look at the small hot flecks. In the middle compare the sunlit rim against the dark hollow. The lower two rows use the same linear half-float storage. Only the shoulder changes. The distinction is subtle here. The largest difference in information occurs **before** these SDR pixels exist.

## Split · What actually reached the lens?

Study 01 combines sky, graded sun and narrow highlights in RGB, stores √(.45 L) and depth in RGBA8, and filters that texture with 52 bilinear taps. Each sample is squared after filtering. The display pass applies a different rational curve per channel, a power of 1/2.2, then noise and byte conversion. See the [stage analysis](SOURCES.md) and [decision rules](PROTOCOL.md).

The [D3-10 probe](../../modules/d3_10_hdr.py) requests linear half float and mixes the three curve coefficients toward one. Zero strength still requests HDR. The original study is the off control. We first ran both supplied versions through the existing browser workflow. The original reproduced the published PNG byte for byte. The probe's final channel peaks were only (187,187,185), despite a native GLES result of (239,225,209) with its intended formats.

### A passing draw can hide the wrong format

The study's r188 bundle exports FloatType but omits HalfFloatType. Passing undefined leaves [the default unsigned-byte type](../../../../../src/core/RenderTarget.js#L300). Linear values above one then collapse to one. The full shoulder maps one to .5 and the display power maps .5 to about 186 codes before noise. This explains the observed ceiling. Our first integrated knee implementation made the same mistake. Its [results](evidence/first-web.json) remain a failed trial.

| Actual WebGL readback | Shipped probe | Checked path |
| --- | ---: | ---: |
| Texture type | 1009 | 1016 |
| Red bits | 8 | 16 |
| Floating component | No | Yes |
| Terrain peak | 1 | 13.9375 |
| Pixels above one | 0 | 315,622 |

The [readback](evidence/reading.json) measures the bound target before focus. The corrected path uses the [r188 enum](../../../../../src/constants.js#L691) when the bundle lacks the export. It verifies framebuffer completeness, component type and bit depth. Both cases use linear RGB. Strength changes only the later display curve. At full strength average browser discrepancy from native fell from 1.149 to .158 codes. At .75 it was .162. [Forcing the fallback](evidence/browser.json) reproduced the original browser PNG byte for byte. This covers software WebGL 2 and a simulated unsupported path. Physical browser devices remain untested.

## Run · Precision, range and linear filtering

![Hot pixels above the byte limit in red, then distributions before and after the lens](evidence/range.webp)

The native float terrain peaked at 13.946. **43,630** of 5,164,824 positions exceeded the original ceiling of 2.222 in at least one channel. The float lens still peaked at 6.300. Errors below compare stored or accumulated RGB against the same stage of a linear float32 draw. They divide summed absolute differences by total reference signal. Lower is better.

| Representation | Before filtering | After filtering | Result at 0.1% |
| --- | ---: | ---: | --- |
| Study √RGBA8 | 1.944% | 3.994% | FAIL |
| Wider √RGBA8 | 1.174% | 2.786% | FAIL |
| Capped √RGBA16F | 1.433% | 4.021% | FAIL |
| √RGBA16F | .0704% | 2.832% | FAIL after filtering |
| √RGBA32F | .0000047% | 2.763% | FAIL after filtering |
| Linear RGBA16F | **.0352%** | **.0463%** | PASS |

Greater precision alone leaves a systematic loss. In the root32 comparison the depth values are identical to the float control. The midpoint of black and unit white becomes .25 after interpolating roots and squaring, instead of .5. Linear filtering removes that bias. Half-float depth rounding still contributes some error. [All stage measurements](evidence/storage.json)

![Controlled point, cluster and low-light tests](evidence/fixtures.webp)

An independent [float64 calculation](FIXTURES.md) found linear half within budget for **24 of 24** cases. In a defocused point at unit input, the byte pipeline retained 11.92% of excess signal, wider bytes 33.95%, encoded half 48.45% and linear half 99.98%. Spreading bytes over four times the range still clipped 75 terrain positions. The dim fixture lost 541 positive channel samples to zero, up from 17. Reject this shortcut for mixed bright and dark sand. The signal comparison holds the same taps fixed. It cannot assess the lens model itself.

## Review · Which curve keeps this sunset?

![Fixed exposure comparison, focused and blurred regions](evidence/fixed.webp)

The table uses native display codes at 0 EV. Focus and blur are RMS horizontal differences in the fixed regions. A rail hit means any channel at 255. R−B is a rough warmth check. We preserve the original appearance where stronger physical evidence is absent.

| Method | Mean | Hollow | R−B | Focus / blur | Rail pixels | Finding |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Off, original bytes | 96.58 | 33.55 | 49.24 | 12.20 / 3.50 | 0 | Control |
| Original on linear half | 97.57 | 33.60 | 50.43 | 12.39 / 3.60 | 2,051 | PASS at 0 EV with a hard limit |
| Full probe on linear half | 95.08 | 33.53 | 45.13 | 11.29 / 3.33 | 0 | PASS, slightly cooler |
| A · Extended Reinhard | 96.00 | 33.55 | 55.54 | 11.69 / 3.43 | 6,471 | FAIL, orange peaks |
| B · ACES fit | 77.79 | 12.77 | 55.86 | 16.13 / 4.73 | 2 | FAIL, dark hollow |
| C · AgX | 109.48 | 28.22 | 47.59 | 12.95 / 3.77 | 0 | FAIL, altered midtones |
| A with soft peak limit | 95.90 | 33.55 | 55.51 | 11.45 / 3.42 | 0 | FAIL, warmth |
| Probe .75 on linear half | 95.67 | 33.55 | 46.35 | 11.54 / 3.39 | 0 | **PASS for this shot** |

### Does exposure explain the differences?

![Native comparisons after matching mean luma](evidence/matched.webp)

All matches landed within .2 codes of the byte control. In table order after the control, offsets were −.032, +.064, +.028, +.521, −.442, +.032 and +.040 EV. The ACES fit and AgX hollows still averaged only 16.95 and 22.42. On the bank the ACES fit sharpens bright edges but buries much of the darker texture. AgX makes the lit grains paler. Extended Reinhard reaches 6,982 rail pixels at matched brightness. [Raw measurements](evidence/curves.json) · [Operators and sources](OPERATORS.md)

**Refinement.** We preserved Reinhard's RGB ratios and bent the peak smoothly above .75 linear. It removed the hard plateau. Among bright lens pixels the mean change in normalized linear RGB fractions fell from .0078 to effectively zero. Yet the matched bank still turned orange, with R−B at 55.97. Preserving ratios alone cannot predict natural-looking mineral color. On the same metric the .75 probe shifts fractions by .223 at fixed exposure. Its advantage is a better visual match to this warm, graded image. True mineral color accuracy is **BLOCKED** without calibrated material and illumination data.

![Response of neutral inputs across stops](evidence/curves.webp)

All curves were nondecreasing on the neutral test ramp. This does not prevent plateaus or shadow crush. At −2 EV the ACES fit mapped 26,897 pixels to black, while the other curves had none. At +2 EV the original shoulder on linear half hit 248,142 rail pixels and the .75 setting hit 2,477 (0.105%, just beyond the flag). The full probe had none and kept the bright grains distinct. The soft knee also had none but flattened the warm bank into broad orange patches. [See the +2 EV stress crops](evidence/high.webp). We did not optimize a moving automatic exposure.

## D1 and D2 · What it costs

Median milliseconds after one warm-up on llvmpipe. The smaller lens output is 1024 × 576 with the same terrain target. Three samples per column provide descriptive timing only.

| Target | Color MiB | Terrain | Full lens | Smaller lens |
| --- | ---: | ---: | ---: | ---: |
| Original RGBA8 | 19.70 | 1111 | 264 | 73 |
| Wider RGBA8 | 19.70 | 1064 | 248 | 65 |
| Linear RGBA16F | 39.40 | 1094 | 482 | 99 |
| Linear RGBA32F | 78.81 | 1255 | 488 | 166 |

Half doubles color storage and nominal sample volume. It keeps two passes and permits refocusing without rerendering terrain. The separate display-only diagnostic took median 13.5–31.6 ms across curves, including an input fetch and output. Shared CPU load makes a speed ranking unreliable. The integrated guarded path adds 23 source lines and removes eight, with no extra sampler, library or history buffer. The shader changes are small. The failed target selection shows where a fresh implementation needs a discriminating test. See [D1/D2 accounting and caveats](METHOD.md#costs-and-build-effort).

**Interactions.** Byte versus linear half after the lens differed by 3.53% with [02 Beckmann](../d3-02-pbr/) alone and 3.92% with [08 filtered glints](../../modules/d3_08_glints.py) alone, relative to each pair's linear half. Both still exceeded the byte range at tens of thousands of sites. HDR also preserves any excess energy in a nonphysical highlight model. It cannot correct that model or remove depth leakage. [Other interactions and decisions to defer](METHOD.md#prior-evidence)

## Deployment decision

- **Storage.** Enable RGBA16F for hot grains or defocus when the attachment and memory budget pass. Keep float32 for diagnostics.
- **Processing.** Store and accumulate linear RGB. Apply exposure, one curve and one display encoding after the lens. Retain depth in alpha.
- **Tone.** Start with strength .75 for this low sun. Choose full strength if highlight headroom takes precedence. The more complex alternatives have no demonstrated advantage here.
- **Exposure.** Keep 0 EV for the original composition. Treat +2 EV as a stress condition. Defer adaptation to a sequence with measurable brightness transitions.
- **Fallback.** If half rendering is unavailable, unverifiable or too costly, switch both shaders and target back to Study 01 together. Preserve the byte baseline for exact reproduction. Defer production defaults until hardware tests and matched photographic evidence are available.

The work is isolated research. It changes neither the engine nor the shared D3-10 probe. [Verification, attribution and limitations](VERIFY.md)
