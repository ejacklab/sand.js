# Reproduce or challenge the comparison

[Findings](README.md) · [Pre-capture criteria](PROTOCOL.md) · [Optical model](OPTICS.md)

All commands start in `research/sand-study-01/d3/research/d3-02-pbr/` on the research branch. The parent [D3 workflow](../../README.md) and original scene stay unchanged. The base is [dev at 417d63f](https://github.com/ejacklab/sand.js/tree/417d63fb5a3ba944570e16b5edd9158598de777d). The review used Linux x86-64 under WSL2, an Intel Core i7-14700F, Python 3.12.3, NumPy 2.4.3, Pillow 12.2.0 and Node 24.22.3. See the [environment and all image measurements](evidence/frames.json) for exact hashes.

## Inspect the saved renders without SRR

With Python, NumPy and Pillow installed, recover the ten 2048 × 1152 captures and the local split viewer.

```sh
python3 -B archive.py evidence --extract ../../.runs/compare02
```

Open `../../.runs/compare02/compare.html` alongside the extracted images. The original stays on the left. Select any other treatment on the right. Move the divider past the same grain to compare it. Native size helps with small highlights. The [viewer template](compare.html) expects the extracted filenames and cannot load them directly from the compressed evidence directory.

The [archive](archive.py) stores zlib-compressed RGB differences modulo 256 relative to the [published PNG](../../../Sand-Study-01.png). It checks that reference, each compressed file and every reconstructed RGB buffer by SHA-256. This preserves full-resolution failed trials and avoids ten copies of most of the same scene. PNG encoding can vary by Pillow version. Decoded RGB is the comparison unit.

```sh
export PYTHONPATH="../..${PYTHONPATH:+:$PYTHONPATH}"
python3 -B -m unittest -v
python3 -B audit.py
```

The [six tests](test_pbr.py) check source isolation, missing and duplicate anchors, equality at the metric cutoffs, decoded measurements, recorded timing statistics and optical controls. The [CPU audit](audit.py) recomputes the angular integrals independently. These steps need no browser, private package or graphics driver.

## Build an interactive study page for one treatment

The extracted viewer compares saved images. A separate executable study can be built with the same original Three.js bundle. This example writes to the ignored D3 output directory. Use a key from [the model list](models.py) for another variant.

```sh
PYTHONPATH=../.. python3 -B - <<'PY'
from pathlib import Path
from checks import save
from experiment import study
from models import apply

source, page = study()
path = Path("../../.runs/preview02/beck15.html")
path.parent.mkdir(parents=True, exist_ok=True)
save(path, page.replace(source, apply(source, "beck15"), 1).encode())
print(path)
PY
```

Open that HTML in a WebGL 2 browser to inspect the interactive version. Reproduction of the measurements below uses the initial focus only.

## Full render and timing replay

The full workflow additionally needs the separately installed [SRR dependency specified by D3](../../README.md#run-an-agent-plan) at revision `0c0271ca9ef1e723986dc93d0513c0db8c5d0516`, Node, and the tested Linux Chrome ANGLE libraries. Private dependency source stays outside this repository. The public artifacts and CPU audit remain usable without it.

Use a trusted local installation. `ANGLE` defaults to `/opt/google/chrome` and points to the directory containing the matching EGL, GLESv2 and Vulkan SwiftShader libraries. This run used the libraries distributed with Chrome 146.0.7680.177. Runtime strings report ANGLE 2.1.27045, GLES 3.1 and SwiftShader Vulkan 1.3.0. Use one writer per output directory. Start a fresh directory after a machine, driver or dependency change.

```sh
export PYTHONPATH="../..${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1
out=../../.runs/pbr02
python3 -B reproduce.py --out "$out"
python3 -B optics.py "$out/optics.json"
python3 -B spot.py "$out/spot.json"
python3 -B bench.py "$out"/review-decision-*.json "$out/timing.json"
```

Use a new timing filename for another sample. The writer rejects different content at an existing path. Repeating the [wave replay](reproduce.py) alone checks that the saved work can be reused. It replays recorded decisions, without making fresh selections. The [decision list](evidence/waves.json) stores each reason and model order. To test a single case, use the runner directly.

```sh
python3 -B run.py verify-width "Do the darker grains retain plausible points?" beckmann beck15
```

To make a fresh compact archive and comparison sheets from a pixel-identical baseline, use an empty destination.

```sh
python3 -B archive.py "$out/archive" --pack "$out"/review-decision-*.json
python3 -B plates.py "$out/archive"
```

The plate labels describe these archived treatments. The packer deliberately refuses to encode an altered baseline against the published image. A valid local rendering with small backend differences can still be reviewed through its own linked frames.

## Capture method and controls

The sandbox blocked normal Chromium startup at a socket operation. The [scene recorder](scene.cjs) runs the pinned Three.js export and original Study 01 with Node. It substitutes a draw recorder for WebGLRenderer and captures the generated textures, camera matrices, instance counts, index buffers, focus uniform and shader bodies. The [GLES replay](replay.py) submits the two draws through Chrome's ANGLE libraries using a surfaceless EGL display. Candidate JS is syntax checked and embedded once in a standalone page. Only its terrain fragment shader is substituted for rendering. The replay rejects a change outside that shader. The tests further isolate the direct term.

This bypasses browser startup, WebGL validation and the renderer's program generation. The original [pinned page and source](../../experiment.py#L10-L21) produced a replay with **zero different RGB pixels** against the published image. The original and candidates share the same serialized scene digest `2b20658ffa746ed842312a6ee2fee68d97d630fb1a7334f9c7dde3ca293fea74`. This validates the original replay for this setup. Browser compatibility of each new shader is a separate question.

The terrain uses a 2304 × 2560 surface and a 3031 × 1704 RGBA8 target. Initial focus 0.352 gives a depth uniform of about 0.56844. The original 52-sample focus shader produces the 2048 × 1152 output. Hardware GPU timings, browser interaction, motion, mobile devices and human preference were not tested. The viewer's image selection and divider logic were exercised with Node and the local assets. Its browser layout was not tested here.

## Split, Run, Review record

The lead read the D3 brief and selected D3-02 alone. A separate research agent checked optics literature. The lead implemented each variant independently and used the existing study loader, guarded replacements, plan validation and artifact checks. The [local driver](run.py) calls SRR directly so several hypotheses can share a single module ID without altering the catalog. The scope object records D3-02. The ordered variants map supplies the actual models and the two probe strengths. No other technology module is loaded.

For every wave the baseline and glint-off control are required along with all selected variants. The [checker](measure.py) checks JS syntax, runs the offline capture, verifies references and measures the resulting frame. Jobs run serially. SRR keys include the generated source and page hashes, checker source, runtime and relevant helper hashes, and saved reference identities. The driver rechecks artifacts and submits the required set to SRR for independent review. Local packets link the original inputs, pages and frames. The public archive keeps the reproducible outputs without the private runtime.

| Wave | Finding and decision | Corrected packet suffix |
| --- | --- | --- |
| Controls | The full probe removed 1,103 pronounced pixels. Compare the three independent hypotheses. | `db18b8bd53b176e7` |
| Slopes | Only Beckmann met both preferences at equal peak. Test narrower GGX for spread and broader Beckmann for the strong local peak. | `3d4323fad01fa50a` |
| Widths | Narrower GGX passed the two counts but raised the peak. Wider Beckmann reduced extreme gains. | `c99940325a971036` |
| Challenge | The independent visual reviewer suggested narrower Beckmann. It concentrated the response but lost points and produced the highest peak. | `7ab00db85e1a0985` |
| Decision | All ten records reused. Hold adoption and keep both 0.15 and the lower-spread 0.13019 for a measured reference. | `0f4096d426369e52` |

Packet names depend on runtime and output paths. Each replay preserves successful checks independently. The [timing harness](bench.py) verified warm-up RGB and raw channel ceiling counts before rotating the launch order. Changing the starting position visits each slot once for the ten-way run. The spread in times and conflicting paired and marginal medians prevent a performance conclusion.

### Independent findings and corrections

* **Image preferences** — The independent visual reviewer checked the actual frames at equal zoom, including shell and foreground controls, and challenged the width choice. PASS for the original Beckmann balance, FAIL for both shipped probe settings under both preferences taken together, FAIL for narrower Beckmann recovering more points, FAIL for avoiding all new hot spots. Evidence for a perceptual improvement over real sand remains BLOCKED by the missing reference.
* **Counting** — The independent technical reviewer caught an error at exact equality. Floating subtraction can turn gray 5 minus gray 3 into 1.9999999999999991. Early spread counts were 7,897 originally and 7,775 for Beckmann 0.15. The corrected method subtracts integer RGB first and weights it by (2126, 7152, 722) with thresholds scaled by 10,000. We regenerated all ten records. Every PNG matched the first run byte for byte. The new counts are 7,982 and 7,902. Point counts and the order of the initial decisions held. The [threshold sweep](evidence/thresholds.json), local peak, 64-code count and paired timing analysis are follow-up diagnostics.
* **Physical checks** — The technical reviewer verified the source hashes, packet links and records, archive reconstruction, the timing summaries and the independent quadrature. The analytic original control, measured angles and initial failed test are in the [optics notes](OPTICS.md). The [bright-spot check](spot.py) replaces only the diagnostic output, reads two material passes and the original direct term, and quantizes glint in steps of 8/255. Recomputing from the rounded inputs predicted 0.061 and 1.198, both within one step of the readings. This identifies a mechanism for the bright grain. Whether that grain has quartz-like reflectance in nature remains unknown.
