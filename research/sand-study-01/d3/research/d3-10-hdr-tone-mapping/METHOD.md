# Matched experiments and limits

Read the [decision rules](PROTOCOL.md) for the order of trials, [pipeline](SOURCES.md) for mechanisms and [curve definitions](OPERATORS.md) for coefficients. The lead inspected the original image, ran the D3 brief and kept the sunset scene dry and clear. Every full frame uses 1,032,192 attempts, ten chips and seed 83704216. No geometry, camera or material settings vary between methods in a comparison.

## Prior evidence

[01](../d3-01-volumetric-lighting/) favored clear air. [02](../d3-02-pbr/) questioned the energy of the original specular lobe. [03](../d3-03-planar-reflection/) concerns wet surfaces. [04](https://github.com/ejacklab/sand.js/commit/be9f9711392e1a7929a7fd9f06c956c4f451af57) reserved aerial perspective for longer distances. [05](https://github.com/ejacklab/sand.js/commit/8d87783082ea6b2284557be3c06ae3653c60a0e3) reported point energy loss and focus-boundary artifacts. [06](https://github.com/ejacklab/sand.js/commit/4a8f0f0ded6fea0f35dbe3e9bf0fc1119b35ac70) showed how strongly local geometry can affect highlight structure. [07](https://github.com/ejacklab/sand.js/commit/e1b4146e799c9640cfc7cfba3fe278ba4111cb96) found weak visible benefits of extra indirect light at the original focus and cautioned against counting it twice. At preparation the 08 branch pointed to dev and there was no 09 branch. We inspected their shipped probes.

Only two external effects directly test the sensitivity of the measured hot pixels to specular peak amplitude. Apply the existing Beckmann .15 from 02, then separately the [08 derivative filter](../../modules/d3_08_glints.py) at one. Compare original bytes with linear half for each. Each pair uses its own half-float reference for error. Neither introduces an operator change. The remaining question about 05 is addressed by measuring radiance on both sides of the original lens and testing a point through its gathering kernel. Occlusion, scattering and sky already feed diffuse or indirect shadow brightness. We held those edits off to isolate the tone response. Changing their weights could move dark colors onto different parts of the curve. Recheck them separately before using this result on a different lighting stack.

## Storage experiment

[storage.py](storage.py) reuses the pinned [02 Three.js recorder](../d3-02-pbr/scene.cjs), [draw replay](../d3-02-pbr/replay.py) and the surfaceless EGL technique of 06. It keeps the original two draw calls, uniforms, 11,796,480 terrain triangles and lens. A group builds the terrain once and draws a separate target per variant. GLES reads the float color attachments as RGBA/FLOAT and bytes as RGBA/UNSIGNED_BYTE. Save linearized RGB plus stored depth in each raw array. For the additional meter draw, stop the same lens shader just before the curve. Save its RGB and the original dither random value in an RGBA32F output. Those arrays and readback passes are diagnostics only.

| Key | Terrain | Interpretation |
| --- | --- | --- |
| byte | RGBA8, √(.45 L) | Original |
| wide | RGBA8, √(.1125 L) | Trade dim precision for 4× the input ceiling |
| capped | RGBA16F, min(1,√(.45 L)), depth rounded to 1/255 before storage | Approximate precision control with the original ceiling. Half rounding also affects rounded alpha |
| root | RGBA16F, √(.45 L) | Remove the hard ceiling while keeping the encoded interpolant |
| root32 | RGBA32F, √(.45 L) | Isolate the remaining filtering error at float precision |
| linear | RGBA16F, L | Proposed intermediate |
| float | RGBA32F, L | Matched numerical reference |

Encoded targets decode after bilinear sampling. Linear targets sum directly. Half and float use highp samplers. The root and linear pair have identical half depth. The root32 and float pair have identical float depth. The half-to-float comparison includes depth rounding. [Independent fixtures](FIXTURES.md) hold sample locations exactly fixed to isolate RGB precision. The relative RGB error at each stage is Σ|test−reference| / Σreference over all pixels and channels. Raw values >1/.45 count genuinely out-of-range positions, distinct from rounding up to byte 255. The [histogram](evidence/histogram.json) floors tiny values to −10 stops, bins peak channels on a log₂ axis and shows log₁₀(1+count) vertically. The clipping panel marks the float crop starting at (660,240), before focus. Its display preview uses simple channel compression for legibility.

## Display experiment

[look.py](look.py) reuses the *same* linear half lens output and dither for every curve. A fullscreen triangle fetches exact pixels, applies exposure 2^EV, the GLSL operator, the original display power and the original dither. This saves rerunning 52 taps for each setting. The full original and full probe display replays matched the integrated native draws byte for byte. [browser.py](browser.py) instead inserts the GLSL directly in the lens. All images are SDR. No bloom, additional renderer tone mapping or color conversion chunk is applied.

Use −2, 0 and +2 EV and one mean match. Bisect [−5,+5] stops 20 times on every eighth row and column with the CPU formula. Measure the full final frame and reject a miss over 0.5 codes. On the same 36,864 samples per frame compare the undigitized, dithered, clamped float64 predictions against actual byte pixels. Reject errors above one code. Shared constants can hide a common transcription error. Neither check establishes perceptual correctness.

[measure_hdr.py](measure_hdr.py) uses luma weights .2126, .7152, .0722 on display codes. Warmth is mean R minus B. Each region pair gives the mean and RMS of horizontal first differences. A rail hit is any channel at 255. Black means all three zero. For the fixed set of 62,118 lens pixels with any linear channel above one, count operator outputs ≥1 before display power and dither. These counts can differ from whole-frame rails. Compare RGB fractions before and after the operator (clamp to gamut then normalize) by mean summed absolute difference. The same diagnostic uses four synthetic mineral colors. This answers a channel-ratio question. It is not a perceptual hue distance. Distinct byte counts on log-spaced neutral samples above one diagnose plateaus even below 255. Dither can mask contours and increase local RMS. Images can look different at equal mean and equal rail count.

The plates show 312 × 162 native crops from (454,240), (808,264), (1030,865), (42,93). The matched and fixed first row always shows the original byte image. The +2 EV plate omits that row. The browser plate uses 328 × 170 from (32,93), (444,240), (1010,860).

## Costs and build effort

Time each draw including clear, submission and glFinish. Keep the first sample as warm-up, report the next three medians for storage and next five for isolated tone costs. The tone diagnostic includes a full-frame float texture fetch, draw and output, so it cannot give the incremental cost of inlining that math. The smaller lens trial halves each output dimension while retaining the same input, UV offsets and 52 taps. The terrain was never reduced. Do not extrapolate to a smaller generated surface, browser frame time or a particular GPU.

The two terrain input textures still cost 45 MiB. Color target sizes exclude depth and the final 9 MiB RGBA8 output. A nominal full lens performs 53 × 2048 × 1152 = 125,042,688 lookups. Counting one return value at texture storage width gives 477, 954 or 1908 MiB per draw. Actual bandwidth depends on bilinear fetches, locality, cache and compression. There are no hardware counters here. Estimated color writes equal one attachment per full coverage before overdraw. All three representations keep the same pass count.

The shipped half probe adds six lines and removes five in study.js. The integrated checked path at .75 adds 23 and removes eight, including a capability gate and coordinated shader branches. Counts use difflib.ndiff before instrumentation. The full probe function is 39 GLSL characters and .75 takes 75. The three new operators take 107, 349 and 960 respectively for Reinhard, ACES and AgX with generated matrix literals. Those sizes describe source burden, not native instruction count. All variants use the same two samplers on terrain and one on the lens. The runtime needs no new framework, LUT, history buffer or automatic exposure state. A fresh agent must maintain paired encoder and decoder changes, distinguish engine enums from GL constants, check target completeness and apply display conversion exactly once. No fresh-agent completion study was run.
