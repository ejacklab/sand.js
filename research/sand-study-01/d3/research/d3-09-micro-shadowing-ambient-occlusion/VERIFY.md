# Reproduction, verification and review

[Decision](README.md) · [Sources and algorithms](METHOD.md) · [Protocol](PROTOCOL.md) · [Tables](RESULTS.md)

## Inspect the result

Open [the divider](compare.html) in a local checkout. It compares four lossless 1024 × 576 previews resized from the full renders with Lanczos. Native crops appear in the report. A single live page needs Python 3.12 and a WebGL 2 browser. It builds from the existing bundled study without the private runner. From the repository root run

```sh
cd research/sand-study-01/d3/research/d3-09-micro-shadowing-ambient-occlusion
preview=$(mktemp -d)
python3 -B build.py graded "$preview/graded.html"
python3 -B build.py original "$preview/original.html"
```

Open either HTML. Try the bank and the bright sand on the right. The original click, arrow and reset handlers remain in the page. Each generated script retains the initial seed, geometry, projection, light, original shader material parameters, 52 samples and initial focus row .352 except for the specific lighting term under test.

## Run the full comparison

Use the repository with parent [dev 5ec9535](https://github.com/ejacklab/sand.js/commit/5ec95354beaaf555a6479d30abb848071c5f56a4). Recorded on Linux x86-64, Python 3.12.3, NumPy 2.4.3, Pillow 12.2.0, Node 24.22.3, g++ 13.3, software Mesa GLES with llvmpipe (LLVM 20.1.2, 256 bits), and Chrome 146.0.7680.177 with SwiftShader. Use a virtual environment with the separate [SRR 0.1.0 checkout](https://github.com/ejacklab/srr/tree/0c0271ca9ef1e723986dc93d0513c0db8c5d0516) installed as in the [shared guide](../../README.md). Keep it outside this repository. The native renderer needs surfaceless EGL and GLES 3. The plates use DejaVu Sans. Start again at the repository root.

```sh
python3 -m pip install numpy==2.4.3 Pillow==12.2.0
cd research/sand-study-01/d3
work=$(mktemp -d)
study=research/d3-09-micro-shadowing-ambient-occlusion
python3 -B -m unittest discover -v
python3 -B workflow.py brief --scene 'Dry sand in low sun' --goal 'Distinguish grain contacts without darkening the hollow'
python3 -B workflow.py run "$study/plan.json" --out "$work/shared"
cd "$study"
python3 -B -c 'import build, terrain, sys; terrain.source_and_surface()[1].tofile(sys.argv[1])' "$work/top.bin"
python3 -B run.py --index all.json "$work/main" original probe low high openSun noValley noHollow noSkyAO noSunAO noGain noAO slopes horizon rays dense short lattice half separate fan graded gradeOnly noHeight
python3 -B visibility.py "$work/sky" "$work/top.bin" dense fan short lattice half
python3 -B bench.py "$work/cost" "$work/top.bin"
python3 -B measure.py "$work/main" "$work"/sky/grid-* "$work/results"
python3 -B views.py "$work/main" "$work/results"
python3 -B targets.py "$work/results"
cp "$work"/cost/timings-*.json "$work/results/timings.json"
python3 -B report.py "$work/results" > "$work/tables.md"
python3 -B -m unittest -v
```

The shared build selects only [D3-09](plan.json). Run the three stateful programs again with the same arguments to check reuse. Use one writer per state folder. Use a fresh folder when changing the inputs or machine. The commands above use one clean state per group. The frame index maps each short name to its folder with preview, script, packed map, sharp frame, focused frame and draw record. The fixture folder contains a numerical archive per orientation. Unit tests check the committed evidence. Compare new measurements with those in [the tables](RESULTS.md) separately. Timing and GPU quantization are environment dependent.

## Browser check

The shared workflow with `--render` stopped at browser launch in this session. The shared build-only pages for baseline and probe matched the independently rendered pages byte for byte. We used direct headless Chrome with the actual generated WebGL pages to check the original, probe, Grid 8 and graded renders. On this browser, the screenshot height includes 87 extra rows. A 2048 × 1152 window initially rescaled the canvas, producing 35.21 levels of apparent error for the original. With 2048 × 1239 and the top 1152 rows, all 2,359,296 original pixels matched the published PNG. Check this control before using the viewport on another installation.

```sh
for name in original probe lattice graded
do
  page=$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$work/main/all.json" "$name")
  google-chrome --headless --disable-background-networking --use-gl=angle \
    --use-angle=swiftshader --enable-unsafe-swiftshader --disable-dev-shm-usage \
    --ignore-gpu-blocklist --user-data-dir="$work/profile" --window-size=2048,1239 \
    --virtual-time-budget=6000 --screenshot="$work/$name.png" "file://$work/main/$page/preview.html"
done
python3 -B browser.py "$work/main" "$work" "$work/results"
```

The [browser results](evidence/browser.json) show 0.196–0.198 mean absolute RGB levels against native rendering, p95 of 1 and individual differences up to 107. Compare on one renderer. The native original also matched the previously computed D3-05 native baseline exactly. The divider passed checks for all four image choices, swapping sides and a 35% split. Chrome screenshots test initial rendering. No new touch-device or focus-latency claim follows.

## Evidence and interpretation

- [Surface generation and drawing](draw.py) executes the selected JavaScript in Node. It calls the read-only [terrain helper](../d3-03-planar-reflection/terrain.py) with reflection disabled, a harmless clip plane below all dry geometry and the first two shader stages only. One indexed draw uses 11,796,480 triangles and a 3031 × 1704 RGBA8 target. The [resolve utilities](../d3-03-planar-reflection/resolve.py) time the two post passes separately with GPU synchronization, excluding readback. All 23 draws have the same height and mineral hashes. Only the five direct-light diagnostics change the alpha hash. The original starting height bytes were reused from the D3-05 cache after matching SHA-256 to this wave.
- [Frame records](evidence/frames.json) store all time samples and hashes. Surface times split at the start of the sunlight scan and valley pass. [Kernel timing](bench.py) measures the actual extracted JavaScript on centered crops at unchanged spacing. Each grid has one warm-up and three timed scans including path setup and an output checksum reduction. This measures the kernel separately from full surface generation. The earlier [prefix measurements](evidence/prefix.json) used the first W×H heights with a different row stride. Those smaller grids are invalid geometry controls. The corrected result supersedes them. The machine was shared. Draws were serial within a group, with no system-wide load control. These are descriptive costs.
- [Scoring](measure.py) uses displayed Rec. 709 luma weights and mean absolute differences over RGB channels. Match a frame to the original with one positive multiplier on displayed RGB, clipping at 255 and iterating three times. The sharp and focused baselines are distinct. Half-open display rectangles from the top left are well (550,370)–(650,418), rim (750,250)–(850,290), middle (590,360)–(830,480), far (1090,48)–(1330,168), near (900,865)–(1140,985) and glint (1545,372)–(1569,396). The reviewer added the lit region (1360,295)–(1710,500) after inspection. The packed map crop starts at grid (1010,1340), spans 240 × 126 vertices and includes the broad term. Its signed difference clips to 0–255 at 128 plus twice the code change.
- [Distance checks](views.py) reuse the packed maps with verified geometry and alpha. Change only eye distance, preserving direction and field of view. The center crop of each 3031 × 1704 viewport is rasterized directly at 256 × 144, decoded and displayed without lens, dither or resampling. [Values](evidence/views.json) cover the same view axis with different footprint sizes. The [synthetic plate](targets.py) shows raw visibility at every vertex of 29 × 29 central patches. Its denser support differs from the 81 samples used to score each rotation.
- [Frame jobs](run.py) key by effective JS and HTML, source, renderer helpers, checker and runtime. The fixtures key the extracted function for each method, source of the tests and ray code, height bytes, compiler and runtime. The timing jobs key the actual executed program and height bytes. SRR also checks the saved record. On reuse we verify the frame and reference file hashes. Gallery and report generation read the outputs afresh. No SRR source or private checkpoints are included.

## Independent review

The independent reviewer verified 132 artifacts across 22 runs before the last noHeight diagnostic. They recomputed mean errors from numerical archives and checked full frames and native crops beyond the central well. On the reviewer's lit patch the matched luma gradient fell from 12.64 to 12.00 after blur and from 17.86 to 16.92 before blur. They identified that the original noGain test removed all authored gain. The lead added a separate height-only ablation. The final replay checked 23 frame records and 138 artifact hashes. The 13 shared tests and eight focused tests passed. Tests include source and runtime invalidation, artifact tampering, flat and edge cases, an intentionally uniform predictor and the rejected visual variants. Node checked every generated study. The repository linter was unavailable in the offline package cache. Engine tests were outside this isolated research.

| Hypothesis | Verdict | Evidence or limit |
| --- | --- | --- |
| A flat surface is clear and a close obstruction changes its center | PASS | Unity on flat for all tested methods. The slit removes more than .15 of clear visibility. A wall beside the border exposes the legacy cutoff. |
| Triangle reference is a useful geometric control | PASS | All 90 small-grid results matched brute-force triangle intersections. Five analytic planes were within .002 at 16,384 rays. A zero-offset brute-force test originally missed immediate solid entry. A tiny lift corrected that test. |
| The diagonal probe solves bias and contacts | FAIL | It reduced rotation range but missed .05 and left interior error almost unchanged. |
| A improves geometry by adding closer radii | FAIL | It darkened contacts and increased real error. |
| B is sufficient with sparse radial checks | FAIL | Good overall error, poor slit and wall centers. |
| C is sufficiently stable across rotations | FAIL | .05296 exceeds .05. Barrier leakage and bands remain. |
| A brightness-only correction explains the contact result | FAIL | A constant matched to each case misses the slit. Grade alone misses the contrast requirement. |
| Short reach or half strength retains the full result | FAIL | Short reach misses the deep hollow, half strength misses narrow contacts. |
| Dense grid traversal meets geometric screens | PASS | Grid 8 and Fan 16 pass on flat, obstruction, mean errors, rotation, slit and wall. Specialized and generic eight-way calculations agree within 1e−6. |
| Raw Grid 8 or sky-only routing preserves the visual target | FAIL | Both regress below .85 of matched rim contrast. Sky-only is .849876 after blur. |
| Graded sky-only Grid 8 meets the selected scene screens | PASS | Matched contrast and detail pass before and after blur. No threshold-black increase or obvious new rim halo. It lifts the well and slightly flattens lit grains. |
| Physical realism, dynamic updates and hardware performance are established | BLOCKED | No matched photograph, calibrated mineral properties, moved-grain trial, hardware GPU or phone measurement. |

## Attribution

All four agents operated as Codex based on GPT-6 as identified by the session. Exact model build and reasoning effort are unknown. Commit identity is separate from research roles.

| Agent | Assignment and work completed | Review responsibility |
| --- | --- | --- |
| /root | Lead. Chose experiments and criteria, wrote candidate code, rendering, scoring and evidence tools, ran the comparisons, checked outputs and made the recommendation. | Final evidence and scope verification. |
| /root/optics09 | Investigated primary publications, cosine weighting, horizon reconstruction, masking and granular transport. | Literature only. |
| /root/rays09 | Built the independent triangle-ray calculation and tested against analytic slopes and brute-force intersection. | Reference verification only. |
| /root/judge09 | Recomputed measurements, inspected images and challenged the contrast and gain conclusions. | Independent reviewer. No implementation role. |
