# Reproduction and review

## Inputs and workflow

Use a clean checkout with the original Study, the shared dynamic workflow and the D3-02 scene exporter and GLES replay. The corrected run used Node 24.24.0, Python 3.12.16 with NumPy 2.3.5 and Pillow 13.0.0, g++ 14.2.0 and the SwiftShader libraries from `@sparticuz/chromium` 133.0.0 (ANGLE 2.1.24600, 8304737811a7). The independent WebGL check used Chromium 158.0.8127.0. The replay reads ANGLE from /opt/google/chrome unless overridden by the ANGLE environment variable. Install [SRR 0.1.0](https://github.com/ejacklab/srr/tree/0c0271ca9ef1e723986dc93d0513c0db8c5d0516) separately as described in the [shared workflow guide](../../README.md). No private SRR code is included.

Start here in the D3-12 directory. Each run needs a fresh scratch folder with a single writer. Subsequent checks on the same inputs can reuse it. All scripts after the two shared plans are local to this research.

```bash
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
export D12_STATE="$work/sun"
here="$PWD"
(
  cd ../..
  python3 -m unittest discover -s tests
  python3 workflow.py run plans/edge.json --out "$work/full"
  python3 workflow.py run "$here/half.json" --out "$work/half"
)
python3 run.py "$D12_STATE" original probe zero half fine
python3 run.py "$D12_STATE" original hard pcss center disk5
python3 run.py "$D12_STATE" original adaptive
python3 evidence.py "$D12_STATE"
python3 -m unittest -v
python3 publish.py "$D12_STATE" "$work/products"
```

Repeat the three render commands and the numerical command to check reuse. The full-strength pilot and [half-strength plan](half.json) are separate. The zero control invokes the transform directly. The local selector substitutes only the horizon region. The baseline and pilot came first. The opposing strip results motivated the half and 31-elevation controls. The angular analysis motivated the hard control and three independent replacements. The wall tail discrepancy and cost of tracing full slices motivated the adaptive trial. Each job starts from the original surface. The numerical join expects the exact named cohort.

For an independent browser comparison run the following on a host supporting headless Chrome. The page contains the full study and renders locally. The extra window height accommodates the browser. The audit checks only the top 2048 × 1152. Do not change the window scale.

```bash
for name in original probe disk5
do
  google-chrome --headless --disable-background-networking \
    --use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader \
    --disable-dev-shm-usage --ignore-gpu-blocklist \
    --user-data-dir="$work/profile" --window-size=2048,1239 \
    --virtual-time-budget=7000 --screenshot="$work/$name.png" \
    "file://$D12_STATE/$name/preview.html"
done
python3 audit.py "$D12_STATE" "$work/products" "$work"
```

For the corrected run, the shared offline [browser capture](../../capture.py) loaded the four local preview pages. The original and probe matched the shared plan byte for byte. The command above reproduces the three pages used by the publication audit. For adaptive, the extra check compared the full browser RGB array directly with `adaptive/focus.png`. The [browser audit](evidence/audit.json) records RGB digests. A different renderer may fail exact baseline or depth identity. Treat that as a blocked replication and investigate before comparison. Timing and environment fields vary across independent runs. Never substitute a fresh run's timing data into the published record.

## Evidence checks

The [renderer](render12.py) instruments the same RHS as the byte assignment. It uploads the resulting mineral map to the original recorded draws. It checks the current GL context, nonempty images, depth digest, range and published baseline. Sharp uses the same cache, color transform and dither with a single center lookup. All ten runs have identical height, mineral/AO and cache depth hashes. The generated HTML contains the uninstrumented candidate. The independent browser comparisons cover original, probe, disk5 and adaptive.

Following D3-10's evidence fix, a saved success alone is insufficient. [Render selection](run.py) binds each job to effective script, instrumented script, page, base, runtime and checker. [Numerical selection](evidence.py) binds the frame hashes, helper sources, protocol and compiler. Each read requires a unique matching checkpoint, its SRR checksum, the expected inputs and exact result keys, then hashes the artifact bytes. [Publication](publish.py) reopens the verified cohort separately for measurements, image assembly and reporting. It checks sample identities against the float maps. Before formatting the tables, it rebuilds the metrics, wall profiles and sample CSV from verified inputs and compares the bytes against the supplied products. The table uses only the rebuilt values. The writer also rejects changed output files before saving. [Final audit](audit.py) regenerates those products and compares browser images and full fields. The [manifest](evidence/manifest.json) covers the twelve core products. The audit separately pins the manifest. This detects accidental swaps in a trusted workspace. It is not an authenticated signature against a party rewriting code and all evidence.

| Check | Outcome |
|---|---|
| Shared workflow suite | PASS, 13 tests |
| Local suites with D12_STATE set | PASS, 14 tests including 672 ray versus all-triangle comparisons |
| Zero effect | PASS, identical raw array, graded alpha, sharp and focused outputs |
| Repeated execution | PASS, all ten render records and the numerical record reused |
| Changed input or checker | PASS, fresh toy jobs executed. Mixed production identities rejected even after recomputing record checksum. |
| Substitution | PASS, copied original render physically overwritten with the probe after checkpoint creation. Redirected reads in the isolated test rejected measurement, image assembly and reporting. |
| Tampering and ambiguity | PASS, altered float bytes, sample array, record checksum and duplicate candidate paths rejected |
| Corrected cases | PASS, distant diagonal, unsupported angles, substituted timing record and altered report inputs |
| Numerical reference | PASS for the tested finite grid, flat, grazing, narrow and wall cases. No measured physical ground truth. |

The first replay attempt reused a GL context across different worker threads. Near-empty output and implausible draw times exposed the error. That scratch run was excluded. Each wave now uses one worker owning the context, with explicit readback guards. An early slice script collided with a Study variable and failed syntax validation. A fixture loader also needed to honor the input buffer's byte offset and length. Both were corrected before accepting results.

A first center calculation let the tangent denominator turn negative on steep clear drops. At index 2832387 the ground drops from −28.83 to −37.83 world units toward the sun. Independent rays returned one while center returned zero. Short-circuiting clearance of at least one horizontal distance corrected 436 vertices. Uniform MAE fell from .001005 to .000761. The adaptive mask also depended on this value. Both were rerendered, the joined analysis rebuilt and a cliff regression added. The earlier figures are failure diagnostics only.

## Correction after the original review

The [first submission](https://github.com/ejacklab/sand.js/tree/04e41795eddc36e0002cd0b493e2fd5775dc8dc9/research/sand-study-01/d3/research/d3-12-contact-hardening-soft-shadows) used the adjacent row at diagonal crossings. [The regression](test_study.py) places one high vertex at (135, 8) on a 145 × 145 grid and reads the shadow at (3, 140). At that distance the outer slices cross the neighboring diagonals. Only the middle slice should be blocked. Subtracting its strip area from the unit disk gives visibility 0.747060 for both methods. The faulty traversal gave 0.604682. The independent 32,768-ray reference gives 0.848328. Five discrete slices still approximate the continuous disk.

The original 6,144 observations missed every changed vertex. The comparison below uses all vertices whose raw visibility changed on the fixed mesh. The reference traces 8,192 rays at each such vertex. These conditional errors describe the correction only.

| Method | Changed vertices of 5,898,240 | Visibility MAE before | Visibility MAE after | Changed focused pixels of 2,359,296 |
|---|---:|---:|---:|---:|
| Five slices | 97 | 0.028663 | 0.003660 | 65 |
| Adaptive | 96 | 0.028732 | 0.003693 | 66 |

The largest focused channel change is 2 of 255 in each case. To repeat this comparison, render the two revisions into separate scratch roots. Read each pair of `visibility.f32` files as float32, select their unequal indices, and call `Disk.value` with the original height grid, step 1.13, those indices, 8192, E, −π/4, R and zero lift. Compare the two corresponding `focus.png` images at native resolution.

The angle regression rejects a disk that reaches zenith and a disk whose outer slice leaves the supported quadrant. The publication regression changes timing, partial visibility error and warmth separately, keeping the frame hashes intact. Before the correction a substituted warmth could flip the focused result to PASS. The original archived timings matched their records.

## Independent review and attribution

For the original submission, COO2 read the actual frames and recomputed both pilot strips. Moving the lower bins by five pixels gave 19.574 versus 22.018 with the same peak pair. COO2 verified the warmth failures and found crisper, darker cuts without an obvious lip halo. The reviewer initially withheld the center decision during correction, then checked the new arrays, wall profiles and costs. At nominal distance 96 the independent projection gave .76385969 and .96517057 at 97 and 98. The center lost both tails and adaptive lost the latter. COO2 verified 12/12 product hashes, 61/61 recorded frame file hashes and all 6144 CSV rows against the numerical array within 5.1 × 10⁻¹⁰. The recommendation passed within this scope. The geometric tail advantage has no demonstrated perceptual benefit.

| Identifier | Model | Reasoning effort | Responsibility and completed work |
|---|---|---|---|
| PingAn, lead | GPT-6 Codex | Unknown | Protocol, kernel implementation, rendering, SRR selection, verification, visual inspection and final decision |
| methods12 | GPT-6 Codex | Unknown | Scientific source review and algorithm selection advice |
| disk12 | GPT-6 Codex | Unknown | Independent finite-area ray reference and all-triangle numerical checks |
| walls | GPT-6 Codex | Unknown | Controlled wall sweeps, analytic widths and geometric failure review |
| COO2, thread 01a2ca79-f891-7160-ad41-dc8421680d94 | GPT-6 Codex | Unknown | Independent angular derivation, read-only image, profile, measurement and recommendation review |
| Codex, correction lead | GPT-6 | Unknown | Fixed the traversal and report checks, added tests and regenerated the full cohort |
| disk_review | GPT-6 | Unknown | Independently evaluated the distant blocker and unsupported angles |
| native_angle | GPT-6 | Unknown | Identified and tested the compatible native EGL runtime |

Agent execution times and resource usage are Unknown. The D1 measurements refer to rendering experiments only.
