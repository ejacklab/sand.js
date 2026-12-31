# Verification record · 31 December 2026

## What ran

[Base revision 5ec9535](https://github.com/ejacklab/sand.js/commit/5ec95354beaaf555a6479d30abb848071c5f56a4) supplies the original study and [D3 workflow](../../README.md). The [Module 01 study](../d3-01-volumetric-lighting/README.md) informed the choice of a light dust control. We reused the unchanged [Module 02 renderer](../d3-02-pbr/replay.py) and its [scene extractor](../d3-02-pbr/scene.cjs). The [Module 03 record](../d3-03-planar-reflection/VERIFY.md) provided a pattern for separate controls and reproduction. No results from their alternative renderers enter the ranking.

* The [pre-render protocol](PROTOCOL.md) has SHA-256 `160a3b716496e20c3ad314e8b290607d05111a9a3155ff8e82b61795b6439489`. [The selection](plan.json) contains only D3-04. The standard workflow built the original page and the half-strength probe. This established syntax and isolation. The later image checks used real shader draws.
* The [recorded environment](evidence/models.json) was Linux x86-64 on WSL2, Intel Core i7-14700F, Python 3.12.3, Node 24.22.3, NumPy 2.4.3 and Pillow 12.2.0. The bundled Three.js r188 code constructed Study 01. Chrome's ANGLE 2.1.27045 libraries ran OpenGL ES 3.1 over Vulkan SwiftShader. No hardware GPU numbers are claimed.
* Browser startup failed at a restricted system socket. The native replay used the same vertex and fragment sources, textures, camera matrices, indexed geometry, depth settings and focus pass. The clear frame matched the published PNG in all RGB channels. The [export test](check_page.cjs) executes the actual bundled Three.js classes and intercepts the final draw. The [viewer test](check_viewer.cjs) exercises local file selection, swapping, fit and split handlers with a simulated document. Neither verifies a live browser window, pointer behavior on hardware or device color management.
* The [dune geometry](scene.cjs) is a deterministic perspective grid of 1,200 × 2,560 quads plus two background triangles. A height function combines asymmetric crests, noise and broad changes in elevation. [The vertex shader](dune.vert) uses an off-axis projection with a 136 m eye above the datum. [The fragment shader](dune.frag) lights the slopes, adds near ripples and fine variation, and keeps the analytic sky out of the air treatment. The geometry byte stream hashes to `33005059d55af308df162523ea6e0a8545aef7e149898f7d988dd8674f861270`. It has no simulated sand transport, measured grain distribution, cast-shadow solution or physically coupled sky.
* The [mask image](evidence/ranges.png) is a small integer label map. 0 is sky, 1 is below 200 m, 2 is 200 to below 1,500 m, 3 is the unscored interval to below 2,500 m, and 4 covers the rest of the visible terrain. It looks nearly black. The masks come from the clear radial range readback, independent of how hazy each image looks.
* [The terrain timing script](bench.py) warms each program and compares its RGB digest with the SRR capture. Each program then occupies each timing slot once. Draws include synchronization and exclude compilation, readback, focus, generation and image encoding. With 6, 7 or 8 rounds the nearest-rank p95 is the maximum. The separate [fragment diagnostic](cost.py) runs three rotations of eight programs, reversing order for the middle cycle. Reconstructed direction and distance changed at most one channel code versus the terrain draws, with maximum mean error below 0.00012. Its shared extra texture is diagnostic overhead. The recorded `capture_s` includes startup, geometry preparation, rendering and image writes in the capture subprocess. Do not interpret it as a draw time.

## Split, Run, Review

An optics researcher checked the literature. The lead selected the comparisons, built the experiments and evaluated images and numbers between rounds. COO1 independently inspected the images and recomputed masked variation. A separate technical reviewer checked the transport, archived measurements and construction of the exports.

The [case runner](run.py) passes one frozen case at a time to [SRR 0.1.0](https://github.com/ejacklab/srr/tree/0c0271ca9ef1e723986dc93d0513c0db8c5d0516). The private dependency stays outside this directory. It records checkpoints and prepares review requests. [Project checks](frames.py) perform the render and validate the result. The observations include the generated shader or script digest, pinned study hashes, helper and driver hashes, scene inputs and relevant control artifacts. The clear control runs before each family. Files are verified on reuse. A missing, conflicting or stale artifact blocks completion. Use a fresh directory for changed inputs.

| Wave | Entries | Decision and evidence |
| --- | ---: | --- |
| controls | 6 | Original clear and two probe strengths on each scene. Repeat entries in [models](evidence/models.json) carry the control measurements. |
| models | 12 | All three independent physical treatments plus controls. The invisible close-up changes motivated a visible interaction stress test. |
| interactions | 6 | [Paired dust and focus checks](evidence/interactions.json) failed to restore the original contrast. |
| refine | 5 | [Directional source on B and double sampling on C](evidence/refine.json). B1 improved the visible light gradient. C4 offered no useful visible gain. |
| weather | 9 | [Protocol](WEATHER.md) and [measurements](evidence/weather.json). A's gray wash motivated a more transparent case. Dustier air exposed a presentation limit. |
| simplify | 7 | [Protocol](SIMPLIFY.md) and [measurements](evidence/simplify.json). A single midpoint preserved the decisions while avoiding the loop. |

All 45 entries reused on replay. They refer to 26 distinct frames. The raw checkpoint paths are local to each run. The public JSON includes the packet identifiers, measurements and hashes. The lossless archive contains all 16 whole dune images and native close-up and interaction crops. The larger intermediate targets, geometry, full close-up variants and local review packets are regenerated by the commands below.

All 13 unit tests passed, including nine archive and export checks and four GLES transport tests. In a fresh folder with the private package off the import path, the clear study and C1 landscape PNGs, the dune geometry, both ray reports and the scale report matched the original files byte for byte.

### What failed and what was corrected

* Before changing the air, an early dune layout put the camera below the foreground and exposed background along the bottom. Other clear layouts showed faceted slopes or overly dark ridges. Raising the eye, refining the grid and using shared slopes produced the frozen clear fixture. None of those layout trials participates in the treatment comparison. Thin interrupted lines remain along some crests in every treatment.
* The first interaction compile omitted the built-in fragment `cameraPosition` used by the unchanged dust module. The [local adapter](render.py) now supplies the same uniform as Three.js. It also compiles the optional depth-weighted focus fragment separately because the reused terrain compiler rejects changes outside the first fragment. The 12 isolated captures matched the first set after rebuilding. The pre-focus estimate decodes the original target in float32, without taps, dither or resampling. Rounding near half a code can affect its last decimal.
* The first dune export called two constructors absent from the study's selected Three.js exports. Independent review caught the failure. The [builder](build.py) now uses the bundled plane and its base attribute constructor, keeping 32-bit indices. The complete C1 scene produced the same 135,243,324 geometry bytes plus the same eight-byte length header as the measured scene. Vertex and fragment digests matched too.
* The technical review independently recomputed the image metrics and checked the scattering sign and linear transport with a separate differential equation solver. It obtained C2 and C4 mean errors of 0.00008326 and 0.00002089, within 0.0000001 of the [recorded results](evidence/rays.json). For C1 the reviewer propagated the clear image's quantization interval through a separate Gauss–Legendre integration. All 16,530 terrain samples at each optical range stayed within a display code. A separate ascending test ray reached two codes of error, consistent with the [larger C1 linear error](evidence/single-rays.json).
* COO1 preferred B initially, then B1 for the warmer distant ridges. The visual review passed B1 at 15 and 50 km and failed both B1 and C2 at 5 km. It found no visible advantage from C4. C1 is the lead's choice for consistency across the tested weather settings and was separately verified against the one-step rule. The review does not establish a human preference.

## Reproduce without private software

Start at the repository root with Python 3.12 and Node on the path. The first block checks the source and captured evidence and generates standalone Three.js pages. It requires no browser, graphics libraries or SRR. The viewer itself opens directly from the checkout.

```sh
cd research/sand-study-01/d3/research/d3-04-atmospheric-perspective
python3 -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
python3 -B -m unittest -v test_air
python3 -B build.py study uniform "$out/study.html"
python3 -B build.py dunes one "$out/dunes.html"
node check_page.cjs < "$out/dunes.html"
```

The following optional commands add actual GLES draws. They require the matching Linux Chrome ANGLE libraries with SwiftShader and a renderable RGBA32F attachment. The default library directory is `/opt/google/chrome`. Set `ANGLE` to another matching directory if necessary. Keep the working directory and `out` variable from the previous block. These two individual renders also work without SRR.

```sh
python3 -B -m unittest -v test_gl
python3 -B transport.py "$out/rays.json"
python3 -B transport.py "$out/single-rays.json" --single
python3 -B scale.py "$out/scale.json"
node scene.cjs > "$out/bed.bin"
python3 -B render.py dunes "$out" one normal dunes-one.png
python3 -B render.py study "$out" clear normal study-clear.png
```

Open [the variant list](variants.py#L14-L20) for the names. `directional` is C2, `one` is C1, `four` is C4 and `angled` is B1. The suffixes `5` and `50` specify alternate optical ranges in kilometres. The unsuffixed physical models use 15 km. Only the six original cases are offered for the close-up export.

## Reproduce the full SRR study

With the private package installed separately as described in the [D3 guide](../../README.md), use a fresh output folder. Allow about 300 MiB for a run and its comparison images. Start from the same research directory as above. The stock build is an isolation check. The six subsequent rounds render and capture the evidence.

```sh
export OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
mkdir -p "$out/evidence"
python3 -B ../../workflow.py brief --scene "Dry Study 01 in low sun" --goal "Preserve bank texture and hollow separation"
python3 -B ../../workflow.py run plan.json --out "$out/build"
for wave in controls models interactions refine weather simplify
do
  python3 -B run.py "$wave" --out "$out"
  if test "$wave" != controls
  then
    python3 -B measure.py "$out" "$wave" "$out/evidence/$wave.json"
  fi
done
python3 -B scale.py "$out/evidence/scale.json"
python3 -B transport.py "$out/evidence/rays.json"
python3 -B transport.py "$out/evidence/single-rays.json" --single
python3 -B diagnostics.py "$out" "$out/evidence/diagnostics.json"
python3 -B diagnostics.py "$out" "$out/evidence/weather-colors.json" --weather
python3 -B diagnostics.py "$out" "$out/evidence/single-colors.json" --simplify
python3 -B bench.py "$out" study "$out/evidence/timing-study.json"
python3 -B bench.py "$out" dunes "$out/evidence/timing-dunes.json"
python3 -B bench.py "$out" dunes "$out/evidence/timing-reduced.json" --reduced
python3 -B cost.py "$out" "$out/evidence/timing-fragments.json"
python3 -B cost.py "$out" "$out/evidence/timing-repeat.json"
python3 -B gallery.py "$out" "$out/evidence"
python3 -B -m unittest -v test_air test_gl
```

Inspect each generated `review-*.md` locally. Repeating the loop on unchanged inputs checks reuse. Compare decoded RGB hashes and masked measurements before comparing file encodings. Library versions, processor load, packet paths and timings can vary. The unit tests check the published evidence. The measurement and gallery commands check regenerated files against their fresh records.

**Found, not fixed.** The clear dune fixture contains faint discontinuous crest highlights. Fitting to a real image, moving the camera and sun, testing mobile and desktop hardware, surveying people, measuring agent build effort and calibrating a joint sky and volumetric solver are outside the evidence here.
