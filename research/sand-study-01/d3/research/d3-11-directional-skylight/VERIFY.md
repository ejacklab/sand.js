# Reproduction and independent review

Start in this directory on the research branch based on [dev 046a36d](https://github.com/ejacklab/sand.js/commit/046a36da25165ac916c53492e61bb5501ed7dffc). Keep the original study, D3 workflow and D3-02 replay alongside it. The project [vision](../../../../../README.md) prioritizes sand-specific measurements. The [study description](../../../README.md) mentions a cleaned beach photograph. No copy was available in the study tree or supplied with this task. We used the published image as the visual reference. Absolute color and physical realism against the photograph remain **BLOCKED**.

## Quick archive check

Use Python 3.12 (tested on 3.12.3) in a virtual environment. The six archive tests verify file digests and source identity, decode lossless frames, recompute primary metrics and check boundary inputs and acceptance rules. The other six tests need fresh runtime evidence.

```sh
python3 -m pip install -r requirements.txt
python3 -B -m unittest -v test_sky
```

## Complete run

Use Node 24.22.3 and the separate private SRR installation from the [shared guide](../../README.md). Keep its source outside the public repository. The [replay](../d3-02-pbr/replay.py) requires Chrome's compatible libEGL.so, libGLESv2.so and libvk_swiftshader.so. Set ANGLE to their directory if different from the default /opt/google/chrome. The original recorded Three.js draw inputs and terrain programs execute in native GLES. The [renderer](render.py) compiles both generated stages, which allows the horizon varying. The shared browser attempt stopped at launch with a closed target. Direct WebGL browser execution remains **BLOCKED**.

Run one writer in a fresh output directory. Run times and driver strings can differ. A different rasterizer can fail the strict original identity check. The trial plans record the actual decisions. The loop below replays them after the investigation.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
out=$(mktemp -d)
mkdir -p "$out/second"
(cd ../.. && python3 -m unittest discover)
python3 ../../workflow.py brief --scene 'Study 01 locked' --goal 'Hollow texture under directional sky'
for wave in pilot models refine lower balance soft valley
do
  python3 run.py "$wave" "$out"
done
python3 bench.py "$out" pilot models refine lower
python3 bench.py "$out/second" balance soft valley
python3 measure.py "$out" pilot models refine lower balance soft valley
python3 report.py "$out" "$out/archive" report
python3 probes.py
python3 zero.py
python3 run.py pilot "$out/repeat"
python3 run.py valley "$out/repeat"
for case in original pilot mask valley valleyMatch
do
  for pass in raw focus
  do
    cmp "$out/$case-$pass.png" "$out/repeat/$case-$pass.png"
  done
done
SKY_RUN="$out" python3 -m unittest -v test_sky
```

For a fresh capture, compare decoded pixels, digest fields, crop statistics and the generated result table. Timings are inherently variable. The runtime consistency check uses captured evidence from the active run for timings and the archive for deterministic fields. Modes measure and panels on the [report command](report.py) independently rebuild those outputs. Report mode regenerates both before writing its table and hash inventory. The original is linked in place. The archive retains full lossless frames for the main comparisons and native crops for every lighting case. The [mask](evidence/mask.webp) covers x 700–1300, y 460–760 of the raw target. For the AO diagnostic the raw coordinates use truncated display bounds times 1.48, and the gate selects green codes under 51. The [render records](evidence/metrics.json) include PNG hashes, raw ceiling counts, shader hashes and scene and alpha identities. Color records use blue minus red, including in F.

## Integrity and negative checks

- The [D3-10 reporting fix](../d3-10-hdr-tone-mapping/VERIFY.md) showed that checking just at capture leaves downstream measurements vulnerable. The [reader](measure.py) requires exactly one current record per requested case, checks its SRR checksum, job, checker, source, environment, filenames and image hashes and decodes the checked bytes. All cases must agree on depth, scene and driver. Provenance protects against accidental substitution. There is no signature against a malicious rewrite of every file.
- **PASS** for baseline identity across 2,359,296 RGB pixels and ten fresh PNG byte comparisons. The second pilot wave and final wave include a second original, pilot, mask, valley and direction-free control. The screen values match the published pilot to rounding.
- **PASS** for reuse of every full-run rendering job. The [regressions](test_sky.py) also run the real SRR cache with a counter replacing the expensive draw, and force misses by changing the effective shader strength and Node identity. The render key includes exact generated script, reference, scene inputs, render checker, support code, protocol, software versions and library hashes. Plan prose does not affect pixels.
- **PASS** for deliberate disk substitution after checkpointing. Replacing the focused pilot PNG with the original in the repeat run blocked measurements, panels and report before output. The test restores the valid file. A competing checkpoint, changed result without a new checksum and stale strength are separate rejection cases.
- **PASS** for [zero strength](zero.py) including raw and final equality for the pilot, gradient, SH, horizon and valley. The shared decision parser requires positive strength, so this test invokes the generators directly. The [GLES probes](probes.py) verified 85 red-channel values to 0.51 code and six height functions. A preliminary diagnostic saturated its own 8-bit encoding, so its scale was reduced from 15 to 11 and rerun. A preliminary report failed to serialize NumPy booleans, corrected before publication.
- **FAIL** for horizon completeness. A level surface gave 255, a surrounding 45° slope 128, a unit x ramp 218, a steep enclosure 0 and one 45° blocker 239. A tall ridge only at x offset two gave 255. That last result verifies the implementation while demonstrating missed occlusion.

## Independent review and attribution

| Identifier | Model | Reasoning effort | Assignment and completed work |
|---|---|---|---|
| AnAn, /root | Codex GPT-6 | Unknown | Lead, experimental design, implementation, rendering, data checks, interpretation and final recommendation |
| /root/sky_science | Codex GPT-6 | Unknown | Primary literature, angular response and transfer assumptions |
| /root/sky_math | Codex GPT-6 | Unknown | Independent numerical verification of diffuse responses and synthetic blockers |
| COO1, 01a2ca79-ba33-7450-a918-a5d22e59e278 | Codex GPT-6 | Unknown | Independent read-only review of actual frames, matched controls, metrics and scope |

The numerical reviewer reported cosine integration over 1,048,576 directions on seven normals. Maximum deviations were below 1.3 × 10⁻⁶ for the hemisphere and 5.6 × 10⁻⁹ for SH. The reviewer also identified the missed ridge and the artistic sun grade. These were agent checks. The executable probes above cover representative expectations independently.

COO1 checked all 32 raw and focused PNG digests, original RGB, depth, selected native regions and areas beyond the hollow. **PASS for valley in this frame** with a 3.51% matched advantage, 96.42% depth retention and no obvious halo, tint or leakage. The direct difference from matched fill was only 0.082 detail code. COO1 rejected pilot for color and texture, balanced for field and blur, and soft for blur and insufficient matched advantage. The visual difference was subtle. No material numerical discrepancy was reported.

The lead accepts the limited recommendation. This single seed and camera helped select the mask. There is no held-out scene, moving-light study, hardware timing, reference radiometry or human preference trial. The strongest evidence concerns the fixed Study 01 image.
