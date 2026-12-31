# Reproduce the D3-06 study

Use [sand.js at 5ec95354be](https://github.com/ejacklab/sand.js/commit/5ec95354beaaf555a6479d30abb848071c5f56a4) plus this research directory. The hash checks in [experiment.py](../../experiment.py) verify the Study 01 source and standalone HTML. Leave all shared files, other modules and the published plates unchanged.

## Environment

Use Python 3.12 and Node.js on PATH. Install the separate, authorized [SRR checkout](https://github.com/ejacklab/srr/tree/0c0271ca9ef1e723986dc93d0513c0db8c5d0516) outside the public repository following the [D3 guide](../../README.md). No remote agent service is needed. The browser checks need WebGL 2. The distance and interaction jobs use the bundled Three.js draws through the [D3-02 recorder](../d3-02-pbr/scene.cjs) and [replay](../d3-02-pbr/replay.py) with our own EGL initialization. They require Linux libEGL.so.1, libGL.so.1 with GLVND dispatch, a surfaceless ES3 configless context and DejaVu Sans for plate labels. Use a few GiB of free disk.

The run used Python 3.12.14, Node 24.22.3, NumPy 2.3.5, SciPy 1.17.0, Pillow 13.0.0, Playwright 1.62.0 and system Chromium 156.0.8078.79 with SwiftShader. Native runs used Mesa 25.0.7 llvmpipe (LLVM 19.1.7, 256 bits). This cloud instance had a four-core quota. Browser times include construction and PNG readback. Native timing samples are synchronized draws. Timings and drivers are recorded with their own evidence.

## Commands

Start in `research/sand-study-01/d3` with the Python environment active. Use the same working directory throughout. Choose a fresh run directory for altered inputs, drivers or code. One writer per directory. Permit minutes for rendering and benchmarking. The output folder holds full PNGs, generated JS, timings, checksums and private SRR checkpoints. Only the browser workflow generates HTML.

```sh
set -eu
r=research/d3-06-granular-geometry
out=.runs/grain
state="$out/final"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pip install -r "$r/requirements.txt"
# Use the locally installed binary or install Playwright Chromium and omit this export.
export CHROMIUM=/usr/lib/chromium/chromium
python -B workflow.py brief --scene "Study 01 dry grains" --goal "Preserve variation and packing across views"
python -B workflow.py run "$r/plan.json" --render --out "$out/browser"
python -B "$r/run.py" "$state" initial
python -B "$r/run.py" "$state" refinement original shape sort mixed partial
python -B "$r/run.py" "$state" main original probe shape sort space mixed partial combined
python -B "$r/run.py" "$state" indexed original sort partial indexed
python -B "$r/run.py" "$state" effects original mixed original-pbr mixed-pbr original-scatter mixed-scatter original-shadow mixed-shadow original-focus mixed-focus --seeds 83704216
python -B "$r/audit.py" "$state" mixed partial combined indexed > "$out/surfaces.json"
python -B "$r/connectivity.py" > "$out/connectivity.json"
python -B "$r/measure.py" "$state" mixed partial combined > "$out/frames.json"
python -B "$r/measure.py" "$state" --interactions mixed > "$out/interactions.json"
python -B "$r/plates.py" "$state" "$out" mixed partial combined
python -B "$r/effects.py" "$state" "$out/effects.webp"
python -B "$r/profiles.py" mixed > "$out/profiles.json"
python -B "$r/selection.py" > "$out/selection.json"
python -B "$r/lod.py" > "$out/lod.json"
python -B "$r/local.py" "$out/local" "$state/original_83704216/near.png"
python -B "$r/timing.py" mixed partial combined > "$out/timing.json"
python -B -m unittest discover
python -B "$r/test_grains.py"
```

Measurement and plate commands include the original, probe, three first trials and Indexed by default when producing all comparisons. Additional arguments name Mixed, Partial and Combined in the order shown. See [photographic comparison](REFERENCE.md#replay) for the optional external photographs. No image downloads are used by the renderer.

## Review the records

Check `READY FOR REVIEW` on the browser job and inspect each SRR Markdown packet. The browser [summary](evidence/browser.json) keeps the two result objects. Job keys pair method and seed. Source scripts in the state directory must match the candidate generator. SRR rechecks checker and observation digests. The driver validates saved output hashes on reuse. It rejects an altered script or frame. The scale plates are lossless native crops. The [control plate](evidence/controls.webp) uses 340 × 156 pixels from (440,245), (1680,127) and (457,855). The [effect plate](evidence/effects.webp) uses 259 × 134 pixels at (1450,310), (515,245), (515,300) and (8,7). Coordinates start at the top left. The file lists in [frames.json](evidence/frames.json) refer to files in each local job directory. [Surface measurements](evidence/surfaces.json) and [generation samples](evidence/timing.json) include hashes of the actual typed arrays. Repeating the commands on the same state reuses render checkpoints. The standalone timing, connectivity, profile, selection and LOD checks recompute. Connectivity uses three workers and checks each regenerated ownership map against the published surface digests.

The fast tests exercise shader and chip isolation, ambiguous anchors, triangle interpolation, orientation bias, evidence completeness and cross-checks on the published JSON. They supplement the full replays. For new runs compare numeric fields, pixel data and hashes independently of timing. Driver, codec and hardware changes can cause different bytes. [Independent review](REVIEW.md) covers visual reservations and the biased selection that led to another trial.

### Verification on this branch

The 13 shared workflow tests and 12 study tests passed. The capture checks covered 108 main frames, eight single-effect frames, seven local frames and two browser controls. All 27 surface records reproduced the same vertex owners in the connectivity check. An independent flood fill matched the graph algorithm in 456 small cases. The 45 full-count timing runs matched the instrumented height and mineral bytes. The two additional count settings contributed 18 scaling runs.

### Trial history

The lead chose the controls after reading the D3 brief. Separate agents researched the geological sources, implemented the isolated changes, tested geometry resolution and reviewed the evidence. The lead ran and checked the same-seed comparisons, set the next questions and retained unsuccessful branches. The independent reviewer identified the orientation confound and challenged whole-frame averages at the focus boundary. [Protocol and later decisions](PROTOCOL.md) separate these stages.

The first native diagnostic read the displayed output framebuffer when it was trying to count saturation on the larger terrain target. Its out-of-bounds results were unusable. We stopped that run, explicitly rebound the terrain buffer before readback, and reran from a fresh state. Only the corrected records appear here. Before the switch, the host's missing standalone libGLESv2.so.2 also ruled out using the previous Module 03 loader directly. Startup through libGL.so.1 with EGL succeeded. The measured native and Chromium frames remain distinct paths.

A surface record compares each pre-stamp jitter state with its matched reference, including shell entries. Matching these values cannot establish the absence of correlations in the deterministic choices. The accepted Indexed trial only removes the specific angle selection observed in Partial. No fresh-agent build-time study or phone performance run was made.
