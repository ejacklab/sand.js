# Independent review

**Keep scattering off for Study 01.** Dense is the strongest external transport experiment here. The improvement is clear on the shadowed test grain, but I cannot reliably distinguish Dense from disabled at the original framing. Its 90 MiB float texture and roughly 4.7 s precomputation on the reported full-frame run need a stronger visual reason.

I reviewed the control, trials, refinement, radiosity and paired SRR evidence against the [protocol](PROTOCOL.md). I inspected the [receiver](evidence/reference.webp), [distance](evidence/views.webp) and [strength](evidence/strength.webp) plates, and the same native Study 01 patch around (811,310) across all six treatments. I recalculated pixel differences from the PNGs using signed RGB subtraction. The pixel counts below use a strict maximum absolute channel difference above eight, a diagnostic of localized changes.

## Which hypotheses survived?

- **Probe FAIL for visibility.** Warm fill remains on the receiver behind the ridge. Its mean linear Y is 0.014488 both open and blocked. At close range it lifts center luma by 5.169 display levels, above the five-level screen. Full-strength highlights in the difference plate follow broad portions of the crowns.
- **Inside PASS for restricted redistribution. BLOCKED for physical translucency.** The receiving grain remains black across the label boundary, while same-grain attenuation responds to path length. In the near crop both light and dark changes follow individual crowns. A label and an axial bridge do not establish a continuous internal light path. Even a genuinely connected crown can have no eligible transfer if represented by one vertex.
- **Bounce and Walk FAIL the diagonal blocker.** Both pass the axial barrier but return 0.03462 and 0.03398 red, respectively, at the dry positive-direction saddle. Walk also raises the open raw RGB error from 0.006960 to 0.007090. Its smaller mean-matched error deserves credit. The first reference reflection already supplies 99.4% of converged receiver Y, so this scene is a weak test of repeated exchange in enclosed pale grains.
- **Dense PASS for the tested blockers and improved external exchange.** The saddle response falls to zero. Averaging the three [channel errors](evidence/reference.json) gives 0.003973 raw and 0.002957 after mean matching. Relative to Bounce these are reductions of 42.9% and 10.5%. The improvement survives a brightness correction. The lit edge still falls short of the reference, with 62.6% of mean Y across the receiver. The comparison changes both spatial support and visibility. It cannot apportion the improvement between them.

## What changed in the rendered sand?

At original focus, Probe changes 450,712 pixels above eight, Inside 921, Bounce 10, Walk 9 and Dense 336. Dense reaches 24 levels in red at (811,310), yet the nearby rim still reads similarly at native size. The probe makes the edge visibly lighter. The apparent extra light stops short of the deep hollow. Every method leaves the full x [515,770), y [350,400) hollow rectangle unchanged in final RGB. This control cannot demonstrate improved detail deep in shadow. On the pale shell crop x [1244,1422), y [533,643), Dense changes 0.137 levels on average and Probe 3.497.

**Paired checks PASS for sensitivity.** I recomputed each paired Dense response minus the ordinary Dense response. Geometry has the largest single absolute change at 11, with three pixels above eight. The maxima for Beckmann, glints, occlusion and sky are 3, 2, 2 and 3. These are display-space interactions. They cannot certify that layered lighting conserves energy.

**Energy PASS within the tested budget only.** All 139 [controlled rows](evidence/bench.json) keep total channel ratios at or below one within tolerance. Source visibility is prescribed, the direct term is artistic and the final debit uses interpolated attributes. Dense rejects interior grazing crossings while the reference allows equality. Nearest mesh edges can have no interior crossing to test. Neither patch convention models finite grains in contact. A calibrated mineral map, closed-grain reference and matched photographs under more than one illumination would be needed to rank natural color or penetration depth. Keep Dense for static close-ups where an illuminated neighbor and a real barrier matter. Do not add it to the four-tap fill.

## Follow-up on reviewed commit 19f1361392

### Axial wall

The original wall raised x=3 alone. The donor's horizontal normal component before normalization changed from 2 to −1. The positive-x dry input fell from 3.561793 to .826913 red. Facing alone rejected the path. Even with the visibility rejections removed in memory the receiver remained dark.

The [corrected profiles](METHOD.md#controlled-tests) preserve both normals, endpoint heights and direct input. All 24 open cases delivered positive RGB across Bounce, Walk and Dense, four materials and two light directions. Every blocked case returned zero. Bypassing visibility in the test copy caused **24 failures** against the unchanged 10⁻⁶ ceiling.

| Dry, positive x, receiver red | Open | Blocked | Blocked with rejection bypassed |
| --- | ---: | ---: | ---: |
| Bounce | .039056 | 0 | .039056 |
| Walk | .038374 | 0 | .038370 |
| Dense | .039056 | 0 | .039056 |

Inside uses shared labels and has no path here. The [regenerated bench](evidence/bench.json) changes only the 32 wall records, including Inside. All 107 other rows, including the saddle, match the reviewed data. The [two-cap ridge](REFERENCE.md) remains a scene comparison. Its changed slopes also suppress candidate exchange. The separate radiosity bypass test confirms that the all-pairs solver depends on visibility at fixed blocked geometry.

### SRR probe identity

The original driver hashed the source before applying the probe. Changing the probe multiplier from .16 to .12 in memory changed the generated script digest from 79a0e663 to 3ef20ba7 (prefixes). SRR reused the previous probe checkpoint. The off checkpoint was also reused as expected.

The driver and renderer now use the same script preparation function. The [regression](test_light.py) runs the actual SRR driver with a temporary state directory and a small metadata file in place of the GPU draw. It checks the recorded JavaScript digests against independently prepared scripts. After two initial misses, both jobs hit on repeat. Changing only the probe expression caused a probe miss and an off hit. Both hit again on repeat. The driver verifies saved artifact hashes on reuse. Use fresh state for the updated driver because the render tool digest changed. The test covers source identity and checkpoint selection. It does not exercise different graphics drivers or concurrent state writers.

### Decision and attribution

The corrected controls support the original recommendation. Keep scattering off for Study 01 and consider Dense for a static close-up. No production visibility kernel, shared module or rendering parameter changed.

| Agent | Responsibility | Model | Reasoning effort |
| --- | --- | --- | --- |
| Codex (/root) | Study lead, reproduction, corrections and verification | GPT-6 | Unknown |
| /root/research | Original study optical sources | Unknown | Unknown |
| /root/implementation | Original sparse transport kernels | Unknown | Unknown |
| /root/representation | Original two-cap radiosity comparison | Unknown | Unknown |
| /root/review | Original independent review | Unknown | Unknown |

The lead performed this correction pass without additional agents.
