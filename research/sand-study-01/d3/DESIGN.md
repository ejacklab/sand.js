# Split, Run, Review for visual quality

## Decision model

The input is a visual question about the current study. For example, a dark hollow might need better skylight, a softer cast shadow, or no change at all. A fixed sequence of twelve effects would spend resources on unrelated work and make an improvement difficult to attribute. The AI lead reads the reference, scene, constraints and prior evidence and decides what to test next. One wave means any number of independent comparisons with the same original. A later wave can choose a different subset or stop.

```mermaid
flowchart TD
  A["Scene, goal and prior evidence"] --> B["AI lead chooses a plan"]
  B --> C{"Valid selection?"}
  C -->|Invalid| H["Hold and explain"]
  C -->|Empty| S["Stop"]
  C -->|Selected| D["Verify frozen baseline"]
  D --> E["Check each selected candidate"]
  E --> F{"Evidence complete?"}
  F -->|No| H
  H --> B
  F -->|Yes| G["Independent review"]
  G --> I{"Lead decision"}
  I -->|Another question| A
  I -->|Keep or reject| S
```

### Split

`workflow.py brief` lists names and review questions from [catalog.py](catalog.py). This step imports no technology modules. Only the AI lead chooses relevance, priority, amount and rationale. A second reviewer should look for a regression beyond the lead's chosen area. The [agent instructions](AI_LEAD.md) make this handoff explicit.

The plan contains a short case ID, scene, goal and ordered run list. Every selected entry has a known ID, an explanation and an optional strength in (0, 1], default 0.5. An omitted ID stays deferred. Explicit skip and defer reasons help the next lead. The optional prior field records the previous finding. Unrecognized fields, paths as IDs, duplicate keys, conflicting decisions and nonfinite numbers fail validation. The JSON cannot supply JavaScript, module paths or commands.

### Run

[experiment.py](experiment.py) loads the pinned Study 01 source and verifies its embedded copy in the offline Three.js page. It uses the original seed 83704216, initial focus 0.352, camera and 2048 × 1152 output. Each selected module exposes one function, `apply(source, amount) -> str`. It changes guarded code anchors on its own fresh copy. A mismatched source stops the run. No wrapper layers or engine edits are required.

[checks.py](checks.py) validates generated HTML and JavaScript, then optionally calls [capture.py](capture.py). SRR checks the baseline first and uses its PNG digest as an input to the independent comparisons. Up to two syntax checks can run concurrently. Full render jobs run serially in the requested order to limit resource contention. Selection order never stacks effects. Multiple strengths of one technique require separate plans.

SRR keys include checker code and observations. Observations capture the pinned source, generated files, relevant module code and amount, Node and Python versions, and, in render mode, capture code, browser executable digest, platform, package versions and baseline reference for candidates. The driver verifies hashes of the artifacts again on reuse. Sharing a checkpoint assumes a trusted local folder and comparable runtime. A driver, graphics library or machine change justifies a fresh output folder. The software renderer is an experimental control.

### Review

The required review set is exactly the baseline plus selected IDs. SRR verifies the checkpoint records and prepares a Markdown request with a link to the plan, frames, executable pages and evidence. Missing evidence, changed artifacts, a browser failure or a failed check blocks that wave. An older packet never establishes that a later wave passed.

The independent reviewer reports PASS, FAIL or BLOCKED per question with evidence and limitations. The lead decides whether to retain the baseline, investigate another candidate or recommend a change. No visual score, timing threshold, automatic merge or production approval is encoded. A future combined trial needs its own explicit design and comparisons against its individual effects.

## Menu of experiments

The table describes the scope of these Study 01 probes. A technology name identifies the research question. Each probe implements a controlled subset of that technology.

| ID and technique | Isolated change | Look for or protect |
| --- | --- | --- |
| [01 Volumetric lighting](modules/d3_01_volumetric.py) | Eight steps through a dust layer with three height checks per step | Visible sunlit dust, missed occluders and blown haze |
| [02 PBR](modules/d3_02_pbr.py) | Blend a dielectric GGX specular response with estimated roughness | Grazing highlights, plastic appearance and energy. Diffuse shading stays artistic |
| [03 Planar reflection](modules/d3_03_planar_reflection.py) | Add a pool and a half-resolution reflected camera draw | Wet scenes only. Check bank alignment. A dry-to-wet pair cannot isolate reflection alone |
| [04 Atmospheric perspective](modules/d3_04_atmosphere.py) | Distance attenuation and a constant airlight color | Far separation and near contrast |
| [05 Depth of field](modules/d3_05_dof.py) | Weight the original 52 samples by depth similarity | Blur leaking across edges. Hidden surfaces remain unavailable |
| [06 Granular geometry and distribution](modules/d3_06_grain_geometry.py) | Facet grain caps while preserving positions and randomness | Domes, chips and silhouette. Distribution stays fixed for this test |
| [07 Granular light scattering](modules/d3_07_granular_scattering.py) | Use four nearby illumination samples for warm spill | Bleeding through thin barriers. This is an approximation of local fill |
| [08 Microfacet glints and sparkles](modules/d3_08_glints.py) | Filter specular spikes using normal derivatives | Lost sparkle and isolated spikes. A still frame cannot test flicker |
| [09 Micro-shadowing and ambient occlusion](modules/d3_09_occlusion.py) | Add diagonals to multi-scale valley sampling | Contact detail, axial artifacts and overly dark gaps |
| [10 HDR and tone mapping](modules/d3_10_hdr.py) | Use linear half-float radiance through blur and vary the highlight shoulder | Color clipping and retained highlights. Requires float render targets |
| [11 Directional skylight and environment lighting](modules/d3_11_skylight.py) | Add cool, upward-facing fill weighted by visibility and occlusion | Readable shadow texture, cool tint, loss of depth. Analytic sky only |
| [12 Contact-hardening soft shadows](modules/d3_12_soft_shadows.py) | Interpolate between two and seven sun elevations. Angular spread increases height variation with blocker distance | Contact definition and distant penumbra. One azimuth only |

Strength controls differ across modules. For 03 the water is always present and strength controls the reflection. For 10 the HDR target is always active and strength controls roll-off. Comparing numeric strengths across techniques is meaningless. When an experiment needs a new static scene, adapt the pinned study and anchors together and rerun the isolation tests.

## Sources

- [Sand.js Study 01](https://github.com/ejacklab/sand.js/tree/b09e1e1477424c9315007f1af0fbae41651ea704/research/sand-study-01) supplied the source and the offline Three.js r188 bundle. The original Three.js license remains embedded.
- [SRR 0.1.0](https://github.com/ejacklab/srr/tree/0c0271ca9ef1e723986dc93d0513c0db8c5d0516) supplies `run_group` and `prepare_review`. The Python project defines the module menu, evidence and review questions. The full workflow requires separate access to this private dependency.
