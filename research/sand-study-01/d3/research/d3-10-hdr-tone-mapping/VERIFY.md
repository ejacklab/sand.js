# Reproduction and review

Use [sand.js at 5ec95354be](https://github.com/ejacklab/sand.js/commit/5ec95354beaaf555a6479d30abb848071c5f56a4) plus this directory. Earlier research branches supplied background. The experiments require only files on dev and this branch. Follow the [D3 setup](../../README.md) with an authorized [SRR checkout](https://github.com/ejacklab/srr/tree/0c0271ca9ef1e723986dc93d0513c0db8c5d0516) outside the public repository. No hosted agent service is needed.

The run used Linux, Python 3.12.14, Node 24.22.3, the [pinned render packages](../../requirements-render.txt), system Chromium 156.0.8078.79 with SwiftShader and Mesa 25.0.7 llvmpipe. Native replay requires libEGL.so.1, libGL.so.1 dispatch and a surfaceless ES3 context with float render targets and float linear filtering. Labels use DejaVu Sans. Allow several GiB for private state, diagnostic arrays, PNGs and generated pages. Native timings use four llvmpipe threads. Jobs shared CPU resources. The evidence cannot predict a phone GPU or a hardware browser frame rate.

## Quick checks

Start in research/sand-study-01/d3 with the Python environment active. Keep this directory throughout.

```sh
set -eu
r=research/d3-10-hdr-tone-mapping
o=.runs/hdr
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export LP_NUM_THREADS=4 MESA_SHADER_CACHE_DISABLE=true
# Omit the next line when using Playwright-managed Chromium.
export CHROMIUM=/usr/lib/chromium/chromium
mkdir -p "$o/results"
python -B -m unittest discover
python "$r/test_hdr.py" -v
```

To generate one interactive standalone study with the automatic fallback, run the following command. The page includes the frozen study's bundled renderer. Click to refocus or press R to reset. Replace partial with original, probe, reinhard, aces, agx or knee to generate another operator. Original here means the original curve on verified linear half. Use the published page for the exact byte control.

```sh
PYTHONPATH="$r" python - "$o/sunset.html" <<'PY'
from pathlib import Path
import sys
from browser import script
from experiment import study
js,page=study()
Path(sys.argv[1]).write_text(page.replace(js,script('partial'),1))
PY
```

## Full replay

The following reproduces the final experiment set. Choose a fresh output directory when changing input data, device or drivers. One writer per directory. Inspect each SRR packet before advancing to a later wave in an exploratory run. The browser verification intentionally requires a working float path for supported cases. The standalone page above falls back automatically.

```sh
python workflow.py brief --scene 'Study 01 sunset' --goal 'test glint clipping'
python workflow.py run "$r/plan.json" --render --out "$o/browser"
python "$r/fixtures.py" "$o/fixtures"
python "$r/hdr.py" "$o" storage plain
python "$r/hdr.py" "$o" display partial original probe reinhard aces agx knee
python "$r/hdr.py" "$o" interaction beck glints
python "$r/probe_web.py" > "$o/results/reading.json"
python "$r/browser.py" "$o/validated"
python "$r/measure_hdr.py" "$o" "$o/results"
python "$r/plates.py" "$o" "$o/results"
cmp "$o/fixtures/fixtures.json" "$r/evidence/fixtures.json"
cmp "$o/fixtures/fixtures.webp" "$r/evidence/fixtures.webp"
```

The browser summary retains the original two result objects. The corrected images and forced fallback are under validated. The plain folder contains each native terrain readback, lens array and integrated image. A curve folder contains four display PNGs and timings. Every measured frame can be regenerated. The committed lossless WebP crops and representative full frame keep the repository smaller. Look at pixels and non-timing fields before comparing hashes across environments. Different codecs or graphics drivers can change bytes.

## Validation and retained failures

- The shared workflow returned READY FOR REVIEW. Repeating the same run reused both browser controls. The [driver](hdr.py) includes the effective scene, actual transformed probe digest, generator and replay sources, arguments and software inputs. Tone jobs include the selected GLSL, Python implementation and both input file digests. The integrated browser jobs hash the complete generated HTML and the browser environment. Replays recheck saved output digests. A changed source can generate a different record with the same destination name, so use fresh state for changed experiments. Driver selection is external. Do not share caches across machines.
- The cache regression exercises real SRR with a lightweight checker body, testing reuse and separate invalidation for changed shader code, lens bytes and probe transformation. Full render jobs also replayed from checkpoints. The [fixtures](FIXTURES.md) reproduced byte for byte in a separate state. Independent review recomputed array errors and image metrics. The independent .75 numerical prediction agreed with native pixels at the reported precision.
- The shipped probe failed the attachment test. A first FLOAT read failed with GL_INVALID_OPERATION. Querying the component type and using the correct read format exposed normalized RGBA8. The first knee attempt in [first-web.json](evidence/first-web.json) checked framebuffer completeness alone. The supported label there describes an extension report. It did not guarantee half precision. To inspect this failure use the unmodified module or the supplied readback script. The final integrated path checks all three conditions and uses 1016 only for this pinned Three.js implementation. Prefer the public constant from a full engine build.
- An early display invocation ran before its lens input existed, a diagnostic page declared a duplicate local variable and a test import picked a similarly named file from 02. Sequencing, block scope and distinct local filenames resolved those harness failures. No failed read or stale frame is used for the final rankings.
- All 13 shared workflow tests and 12 HDR tests passed. They check frozen source, zero-strength semantics, known values and faults, monotonicity, screen means, target type, error bounds and SRR identities. All seven generated scripts passed Node syntax and targeted ESLint checks for undefined names, redeclarations and unreachable code. Samples from the actual lens matched float64 predictions within one display code. A common error in both formulas could escape detection. Study 01 provides no calibrated mineral reflectance, photographic match or display metadata.

## Verification when building reports

Both [measurements](measure_hdr.py) and [comparison images](plates.py) read the SRR record for each job. They check its checksum, job name and filename, then decode the exact bytes verified against its output digests. Curve records must reference the same lens data and byte control. The full browser probe must use strength one and the recorded baseline. All six browser images are verified, including the forced fallback. The four capability results must also agree with the saved SRR records.

Repeated runs can write multiple summaries for the same jobs. Reports ignore summary timestamps and stray PNGs. If a job has missing or competing records, inspect the output directory and rerun in fresh state. A failed input check leaves existing reports untouched.

During merge review, the full replay reproduced all seven WebP files. Two substitutions in scratch copies reproduced the original reporting errors. Replacing `partial/high.png` with `probe/high.png` hid 2,477 clipped pixels. Replacing `validated/forced.png` with `validated/supported.png` left a stale zero-change result despite 1,991,089 different pixels. Both reporting commands now reject both swaps before publishing any output. Four regression tests cover frame and lens substitutions, changed records, mixed inputs, ambiguous records and inconsistent capability data.

## Attribution

| Identifier | Model | Reasoning effort | Assigned work and review |
| --- | --- | --- | --- |
| Codex /root | GPT-6 | Unknown | Led SRR, set thresholds, built and ran native and browser experiments, diagnosed attachment failure, refined curves, checked evidence, wrote recommendations and reviewed the final diff |
| /root/research | GPT-6 | Unknown | Researched primary sources and pipeline behavior, checked references |
| /root/implementation | GPT-6 | Unknown | Implemented and smoke-tested the initial GLSL and NumPy operators, documented conventions |
| /root/representation | Unknown | Unknown | Built and reproduced the independent numerical storage and lens fixtures |
| /root/review | Unknown | Unknown | Independently reviewed actual crops and SRR evidence, recomputed key numbers and verified the corrected browser result |

Codex performed the merge review, added the report checks and regression tests, and verified the replay. The original rendering code and research evidence remain unchanged.

See [independent findings](REVIEW.md) for the reviewer's verdict. No execution metadata beyond observed measurements and available identifiers was inferred.
