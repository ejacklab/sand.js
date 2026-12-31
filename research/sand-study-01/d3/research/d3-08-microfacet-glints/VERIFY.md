# Verification, review and reproduction

## What was held fixed

The base is [dev 5ec9535](https://github.com/ejacklab/sand.js/commit/5ec95354beaaf555a6479d30abb848071c5f56a4). The [project vision](../../../../../README.md) prioritizes stable grains over changing viewing distance. The [design principles](../../../../../DESIGN.md) favor a local change with minimal state. The [D3 workflow](../../README.md), [experiment design](../../DESIGN.md) and [lead instructions](../../AI_LEAD.md) guided the selection. The SHA-256 of the [initial protocol](PROTOCOL.md) is `4bdb8dcb9ff5d253adb2e423594fd75007a7314839501e3bb0299d41d677426a`.

The [source study](../../../study.js), [offline page](../../../Sand-Study-01.html), [published image](../../../Sand-Study-01.png), [shared glint probe](../../modules/d3_08_glints.py) and [Module 02 replay](../d3-02-pbr/replay.py) are unchanged. Linux x86-64 on WSL2, Intel Core i7-14700F, Python 3.12.3, Node 24.22.3, NumPy 2.4.3, Pillow 12.2.0 and SciPy 1.17.1 were used. Chrome's ANGLE 2.1.27045 and SwiftShader libraries provided OpenGL ES 3.1 through Vulkan. The JSON records include source, page, library, helper, output and scene digests.

**Initial browser check blocked, independently verified before merge.** The optional shared WebGL smoke test stopped at Chromium startup with `setsockopt: Operation not permitted`. The native GLES replay executed the real shader programs using the original Three.js draw inputs. The original output was pixel-identical. The native header supplies the camera position built-in for C, as Three.js does for WebGL. JavaScript syntax and every viewer source tile were checked, including placement and ordering. A separate Chromium WebGL 2 run matched every decoded RGB pixel for the original, stock probe and A1 against the archived frames. The viewer matched all 110 tiles across the three modes and five positions, including checks of the phase label and side swap. Hardware timing, device precision, mobile thermals and human visual preferences remain untested.

## Split, Run, Review

| Contributor | Model | Reasoning effort | Assignment and work | Review responsibility |
| --- | --- | --- | --- | --- |
| Codex `/root` | GPT-6 | Unknown | Read the project, specified gates, chose cases, implemented shaders, replay and diagnostics, analyzed results and wrote the report | Lead validation, final decision and scope verification |
| `/root/glint_optics` | Codex GPT-6 | Unknown | Cloud literature review of quartz, angular filtering, footprint integration and stochastic populations | Scientific rationale and limitations only |
| `/root/glint_review` | Codex GPT-6 | Unknown | Independently inspected native captures, compared all ten image and source digests, recomputed motion, spot losses, matched brightness and timing summaries | Independent regression and conclusion review. No code edits or GPU reruns |

The lead supplied [the selection](plan.json) to the existing dynamic Python workflow. It built the original and full probe in isolation. The private [SRR checkout](https://github.com/ejacklab/srr/tree/0c0271ca9ef1e723986dc93d0513c0db8c5d0516) ran [one project check](frame.py) per selected frame on a single render thread. The [driver](run.py) validated the scripts, emitted a required-case review packet and reverified outputs on reuse. The lead and independent reviewer inspected images and measurements. SRR itself supplies no optical judgment.

| Wave | Required entries | Result and next decision |
| --- | ---: | --- |
| [Controls](evidence/controls.json) | 6 | Matched original, three removals, all three removed and full probe. Dominant mineral light justified isolating direct red. |
| [Models](evidence/models.json) | 6 | Same original, off and probe plus three independent candidates. The [motion tests](motion.py) found false glints in A despite better RMS error. |
| [Refine](evidence/refine.json) | 7 | Added only the [one-sided limiter](FOLLOWUP.md). [Direct rerenders](follow.py) matched the predicted minimum and challenged it on a second patch and changed caps. |

SRR reuse covers the full-frame captures. The uncached diagnostic programs explicitly generate new linear, timing and geometry evidence. Their source and settings are in this branch. Keep one process per wave, one writer per output directory and fresh paths for changed studies. The runner's keys include the bytes of the **effective** generated script, its digest-based name, the checker file digest, input hashes, helper scripts, runtime versions and graphics libraries. The checker reads the same verified bytes the driver keyed. Fixed camera, seed, lighting and material are in those scripts. A change to an unrelated candidate leaves other scripts intact. Output checks include decoded RGB, target alpha and scene identity.

## Independent verdicts and defects

* **PASS for identity and repeatability.** All 19 full-frame entries reused on a repeat. A separate empty directory reproduced original, off, probe and A1 as byte-identical raw and focused PNGs. The independent check confirmed the ten case digests. An early local import represented an empty test package marker as connector status text. Restoring the published zero-byte file enabled the complete shared suite. A first draft also failed the shader anchor check before rendering because the original mineral multiplier was missing in the search string. The exact anchor now includes it.
* **PASS for discriminating controls.** A known pair of peaks plus a planted false spike produces five false samples over five phases. Off, a half-strength target, a misplaced column and reversed motion are detected. The packed direct-light test reconstructs the ordinary full-frame raw red from the off input to within 1.01 codes, allowing for quantization at both ends. Wrong position and order exceed this tolerance. The SRR regression substitutes a byte receipt for GPU work. First calls miss, repeats hit, changing only the probe denominator invalidates just that probe, and changing a shared observation invalidates both.
* **FAIL for the stock probe, A, B and C as replacements.** The [results](README.md) retain negative evidence. The early float readback rejected a tiny negative from interpolation. The diagnostic now records the lowest value, clamps only roundoff and still rejects substantial negative or nonfinite values. C uses correlated thresholds, so it cannot support a general claim against independent stochastic glints.
* **PASS for A1 under the pooled motion rule.** Independent recomputation of the point/ellipse minimum matched all 576,000 direct samples across the three original patches. At the far setting, retention was 75.83% overall and 76.42% when the final endpoint was excluded. At the first and last positions it fell to 73.44%. The reviewer found weaker pinpricks and an unchanged hollow and shell outline. The maximum observed loss is visible on the [fourfold crop](evidence/spot.webp). Only 65 pixels lost at least eight luma codes. The mean loss was 0.04025. After the lens the reduction in variation relative to equally dimmed point glints was just 3.47%.
* **BLOCKED for a physical or universal recommendation.** The numerical target integrates the original artistic shader. It cannot establish a correct mineral reflectance or a perceptual win for a still. A longer camera track, changing light, new seeds, real mineral samples and hardware evidence are missing. Further tuning on these patches risks fitting the screen thresholds.

## Interactions and scope

* [D3-01](../d3-01-volumetric-lighting/README.md), [D3-03](../d3-03-planar-reflection/README.md) and [D3-04](https://github.com/ejacklab/sand.js/tree/be9f9711392e1a7929a7fd9f06c956c4f451af57/research/sand-study-01/d3/research/d3-04-atmospheric-perspective) support a dry, clear close-up. We added no dust, pool or haze.
* [D3-02](../d3-02-pbr/README.md) found that the original specular response can exceed its light budget. Beckmann 0.15 replaces both the direct term and the micro expression. Blind stacking would either fail the guard or remove A1's effect. A fresh footprint integration of that BRDF is deferred. A1 does not repair energy conservation.
* [D3-05](https://github.com/ejacklab/sand.js/tree/8d87783082ea6b2284557be3c06ae3653c60a0e3/research/sand-study-01/d3/research/d3-05-depth-of-field) found energy loss for thin highlights when interpolating the encoded cache. This justified the paired pre/post measurement with the original lens. We did not change the lens. Even a filtered lens cannot recover light lost at the cache ceiling.
* [D3-06](https://github.com/ejacklab/sand.js/tree/4a8f0f0ded6fea0f35dbe3e9bf0fc1119b35ac70/research/sand-study-01/d3/research/d3-06-granular-geometry) identified sensitivity to grain representation. Facets change normal derivatives. The only added interaction uses the unchanged [cut probe](../../modules/d3_06_grain_geometry.py) at 1 versus 0, at the middle camera only. Each pair uses its own dense reference. The [result](evidence/follow.json) gives A1 only a 2.2% spatial advantage over equal-mean dimming on the cut bed. The wider geometry campaign was unnecessary.
* [D3-07](https://github.com/ejacklab/sand.js/tree/e1b4146e799c9640cfc7cfba3fe278ba4111cb96/research/sand-study-01/d3/research/d3-07-granular-light-scattering) reported little visible scattering here, with a maximum two-code interaction for its filtered glints. We kept diffuse exchange disabled. Its [independent review](https://github.com/ejacklab/sand.js/blob/e1b4146e799c9640cfc7cfba3fe278ba4111cb96/research/sand-study-01/d3/research/d3-07-granular-light-scattering/REVIEW.md) motivated the deliberately defective controls and effective-source cache test.

## Distance check after review

The [original commit](https://github.com/ejacklab/sand.js/commit/2fff004240e3c18f74bf9c2b0f647dcfe82bbef1) credits AnAn. For the follow-up, Codex (GPT-6) reproduced the browser and distance checks, corrected the diagnostic and added regression tests. The glint_metrics reviewer recomputed motion and retention, and glint_fix_review checked scope and evidence consistency. Reasoning settings were unavailable.

The review used Mesa 25.0.7 llvmpipe on Linux with software GLES 3.2. The local ANGLE library did not export `eglGetPlatformDisplay`. The [Mesa results](evidence/range.json) are an independent check. The [original measurements](evidence/follow.json) retain their SwiftShader provenance.

At 1.45× and phase 0.5, interpolated sunlight visibility reached −0.00420. At 1.50× the 8 × 8 reference included a mineral red value of −0.0320. Raising that value to 1.3 produced a nonfinite result. The [packed diagnostic](motion.py) now bounds both inputs below at zero before computing direct light. It preserves visibility above one, the four-sample method's separate bounds and the strict rejection of nonfinite or significantly negative readbacks. Full-frame shaders and the original protocol are unchanged.

Run the following from the D3-08 directory with the analysis dependencies below, Node and Mesa's surfaceless EGL and GL libraries. This independent sweep needs no private runner.

```sh
out=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 LP_NUM_THREADS=2
export LIBGL_ALWAYS_SOFTWARE=1 MESA_SHADER_CACHE_DISABLE=true
python3 -B range_check.py "$out/range.json"
```

[The sweep](range_check.py) uses the original near/far planes of 2,000 and 9,000 through 1.50×. At 1.60× it extends the far plane to 18,000 for all paired draws. The four distances use the same five horizontal phases and 64-sample target. Use the pooled criteria in [the protocol](PROTOCOL.md). Differences across drivers near the retention cutoff matter. A single extra passing crop at 1.45× does not establish a continuous operating range.

For a fresh full run, regenerate the motion and follow-up records together. They now include a digest of the diagnostic so that the old float arrays cannot silently enter a new comparison. Use [the original commit](https://github.com/ejacklab/sand.js/commit/2fff004240e3c18f74bf9c2b0f647dcfe82bbef1) to reproduce the historical unguarded run.

## Reproduce locally

Start from a checkout of this research branch. The offline viewer needs only the adjacent evidence directory. For analysis, use a Python 3.12 environment and Node on PATH. The following checks and standalone exports work without private software. One cache test skips if SRR is unavailable.

```sh
cd research/sand-study-01/d3/research/d3-08-microfacet-glints
export OPENBLAS_NUM_THREADS=1
python3 -m pip install -r requirements.txt
python3 -B -m unittest -v test_glints
out=$(mktemp -d)
python3 -B models.py original "$out/original.html"
python3 -B models.py probe "$out/probe.html"
python3 -B models.py limited "$out/limited.html"
```

Each case name in [the generator](models.py) produces a self-contained r188 page. Open locally in a WebGL 2 browser. The input pages already contain Three.js. No engine rebuild is needed.

For the full run, install SRR separately using the [D3 guide](../../README.md). The native replay needs compatible `libEGL.so`, `libGLESv2.so` and `libvk_swiftshader.so`. The default directory is `/opt/google/chrome`. Set `ANGLE` for another compatible directory. The diagnostic needs float color attachments. Allow about 300 MiB for a fresh run and its reports. Continue from the directory above.

```sh
set -e
out=$(mktemp -d)
mkdir -p "$out/evidence"
(cd ../.. && python3 -B -m unittest discover -v)
python3 -B ../../workflow.py brief --scene "Study 01" --goal "Preserve real glints under motion"
python3 -B ../../workflow.py run plan.json --out "$out/build"
python3 -B run.py controls "$out"
python3 -B run.py models "$out"
python3 -B motion.py "$out"
python3 -B run.py refine "$out"
python3 -B bench.py "$out"
python3 -B follow.py "$out"
python3 -B measure.py "$out" "$out/evidence"
python3 -B archive.py "$out" "$out/evidence"
python3 -B -m unittest -v test_glints
for wave in controls models refine
do
  python3 -B run.py "$wave" "$out"
done
```

The shared suite and updated focused suite each passed 13 tests. The last three commands test cache reuse. Fresh packet names and timings depend on the output path, environment and machine load. The unit tests inspect the checked-in archive. Compare fresh report values and decoded RGB hashes before comparing encodings. The [timing archive](evidence/timing.npz) contains the original pre/post uint8 crops. Five `check-*.npz` files hold float32 point, A1 and 64-sample arrays in phase, row, column order. The [motion report](evidence/motion.json) lists the hashes of larger all-model diagnostic files rebuilt locally. No private SRR source is distributed.
