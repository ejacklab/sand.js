# Reproduce D3-07

Start from [dev at 5ec95354be](https://github.com/ejacklab/sand.js/commit/5ec95354beaaf555a6479d30abb848071c5f56a4) plus this directory. The other research branches provide background. No checkout of 04–06 is needed. Follow the [D3 setup](../../README.md) with an authorized external [SRR checkout](https://github.com/ejacklab/srr/tree/0c0271ca9ef1e723986dc93d0513c0db8c5d0516) outside sand.js. The tested stack was Python 3.12.14, Node 24.22.3, [pinned Python packages](../../requirements-render.txt), system Chromium with WebGL 2 and Linux Mesa 25.0.7 llvmpipe. The native jobs need libEGL.so.1 with surfaceless configless ES3 and libGL.so.1 dispatch, plus DejaVu Sans. Allow a few GiB for the state and generated frames. No external model or downloaded photo is used in rendering.

Run in research/sand-study-01/d3 with the environment active. Use a fresh state directory after changing code, drivers or inputs. The shell commands below preserve published evidence.

```sh
set -eu
r=research/d3-07-granular-light-scattering
o=.runs/light
mkdir -p "$o"
export LP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MESA_SHADER_CACHE_DISABLE=true
export PYTHONDONTWRITEBYTECODE=1
# Omit if using the Playwright-managed browser.
export CHROMIUM=/usr/lib/chromium/chromium
python workflow.py brief --scene 'Study 01' --goal 'grain transport'
python workflow.py run "$r/plan.json" --render --out "$o/browser"
python "$r/run.py" "$o/main" controls off probe
python "$r/run.py" "$o/first" trials inside bounce walk
python "$r/reference.py" "$o/reference"
(cat "$r/dense.js"; sed 's/function transport(/function sparse(/' "$r/transport.js"; cat "$r/bench.js") | node > "$o/bench.json"
python "$r/run.py" "$o/second" refined dense
python "$r/run.py" "$o/controlpairs" paired off-pbr off-geometry off-sky off-ao off-glints
python "$r/run.py" "$o/pairs" interactions dense-pbr dense-geometry dense-sky dense-ao dense-glints
python "$r/cap.py" "$o"
python "$r/scale.py" > "$o/scale.json"
python "$r/measure.py" "$o" "$o"
python -B -m unittest discover
python -B "$r/test_light.py"
```

Inspect the browser summary and SRR review packets. The [browser record](evidence/browser.json) keeps the two result objects under evidence. The four named main distances in [frames.json](evidence/frames.json) correspond to study, near, mid and far PNGs in each job folder. Suffix 50 denotes half strength. The full frames stay in the state directory. The lossless comparison plates preserve native crops. For future runs compare image hashes and numerical fields separately from timing and file metadata. Codec and driver differences can change bytes.

## Capture and measurement

[render.py](render.py) adapts [Module 06's native camera sweep](https://github.com/ejacklab/sand.js/blob/4a8f0f0ded6fea0f35dbe3e9bf0fc1119b35ac70/research/sand-study-01/d3/research/d3-06-granular-geometry/views.py) and reuses the unchanged [Module 02 recorder](../d3-02-pbr/scene.cjs) and [replay](../d3-02-pbr/replay.py). The recorder exports Study 01's terrain and lens draws. A second Node run of the pinned generator adds a winning label on each successful height update without consuming random numbers. Its baked float map goes to texture unit 2 through GLES. Each vertex reads the map at its own coordinate and passes the result to the fragment shader. The original two textures, terrain geometry, 11,796,480 terrain triangles, lighting, material and 52-tap lens remain fixed within each comparison. This is an offline implementation. Only the baseline and original probe were also tested through Chromium.

The study view uses the original focus. For the sweep keep vertical direction cosine .40, rotate nothing and move the camera along the original axis. Keep field of view and output size. Set near/far clips to 100/18000 and subtract the change in eye z before encoding depth. Focus at the origin. Compare the same central window to avoid distant scene margins. The mid and study views differ in focus. Effects use the original focus, [Beckmann .15](../d3-02-pbr/models.py) or the unchanged D3-06, 08, 09 or 11 probe at strength one. Each pair uses one effect only.

[measure.py](measure.py) uses display luma 0.2126 R + 0.7152 G + 0.0722 B in 8-bit codes. Center x [664,1384), y [396,756) uses the top-left origin. Detail is RMS of horizontal first differences. Residual is mean absolute luma change after subtracting the mean signed change. Clipping counts any channel reaching 255. The 3031 × 1704 pre-lens target records a pixel count, final center a percentage. Rim and hollow use x [515,770) and y [245,285), [350,400) respectively. Interpret those names only at original focus. Distance and strength crops measure 360 × 170 starting at (844,491) and (440,236). GPU timings use wall time around each synchronized draw and exclude uploads and readback. The first draw includes warm-up. [Scale](scale.py) records one cold process per count and treatment including ownership generation, with the peak sampled before hashing and map serialization. Jobs shared a four-core quota.

## Review history

The lead selected the controls and three independent questions before capture. Separate agents researched optics, implemented the sparse models, solved the diffuse reference and reviewed the evidence. The lead built the blocked paths and Dense follow-up, inspected frames and tested the controls. See [protocol](PROTOCOL.md) for the order of decisions and [review](REVIEW.md) for remaining doubts. The test for attenuation initially compared every material to dry coefficients. Correcting the test to use the documented coefficients verified all four separately.

All 13 shared workflow tests and five D3-07 tests passed. We checked JavaScript syntax and scoped ESLint rules for undefined variables, redeclarations and unreachable code. A fresh capture with the final dispatcher reproduced the 36 initial off, probe, Inside, Bounce and Walk RGB hashes. SRR rechecked the eight Dense and ten interaction frames. Regenerated plates and reference outputs matched byte for byte. The four full-count transport digests in the independent timing sweep matched the corresponding rendered maps. The tests do not estimate an AI agent's build time or establish GPU performance on consumer hardware.

## Pre-merge regression checks

Run the two test commands above for 13 shared workflow tests and eight D3-07 tests. The three additions exercise the matched wall with an in-memory visibility bypass, the blocked radiosity solver with and without visibility, and actual SRR reuse after a probe-only change. The cache test substitutes a metadata writer for the rendering subprocess and inspects the stored input digests. No production files are mutated by these tests.

For the [correction pass](REVIEW.md#axial-wall), rerun just the bench pipeline above and compare its output with evidence/bench.json. The controls, camera sweeps and two-cap geometry have unchanged inputs. No full study rerun is needed. The driver hashes the renderer file as well as the effective script, so checkpoints from the older driver have a different identity. Once updated, edits confined to the probe leave baseline inputs unchanged.
