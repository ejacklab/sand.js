# Clear. Simple. Direct.

**Sand.js design philosophy** · Working principles for an engine that AI agents will build, use and maintain alongside people.

A developer asks an agent to deepen one footprint without moving it or changing the surrounding rim. How much of the engine should the agent have to understand? Ideally, it can identify the footprint, change its depth and verify the result. It should be able to leave tile allocation, coordinate transforms and shaders alone.

That is the goal of **D2, build simplicity for AI agents**. We want a higher chance of getting the requested behaviour right on the first attempt, with less effort when requirements change.

## Three design principles

| Principle | Design choice | Review question |
| --- | --- | --- |
| **Clear** | Name the action and its effect. Make units, coordinates, defaults and side effects explicit. | Could a caller tell what will change and what will stay fixed? |
| **Simple** | Give common tasks a short path with sensible defaults. Keep advanced controls available when a real use case needs them. | Which decisions can the library make reliably for the caller? |
| **Direct** | Trace an operation from its public entry point to the code that does the work. Keep layers that serve a concrete purpose. | What would break or become harder to change if we removed this layer? |

### One call can still hide intent

[Sand Study 01](research/sand-study-01/study.js) evaluates a height contribution at each sampled location with this internal helper.

```js
h += hollow(a, b, 564, 333, 381, 76, .155, 78, 14, .185);
```

Which number controls depth? The first two arguments locate the sample. The signature identifies `78` as the depth parameter and `14` as the bank parameter. These are procedural coefficients in the study. The photograph supplies no physical scale.

For a surface with calibrated units, a **proposed** public API could express the edit directly.

```js
sand.setFootprintDepth({ id: "left-heel", depthMm: 12 });
```

The proposed contract sets the centre of the depression 12 mm below the surface that existed at that point immediately before the footprint was created. Repeating the same edit leaves the result unchanged. The footprint’s horizontal position and rim stay fixed. An unknown ID leaves the terrain unchanged and produces an error naming the missing footprint. This is an API sketch for a future editable scene. The current study renders a fixed heightfield.

The library could resolve the ID and convert units once per edit, then use a numerical helper in the inner loop. A readable public interface and efficient internal code can coexist.

## Selective specialization

**Keep Three.js unchanged by default. Replace only the outermost operation that needs sand-specific behaviour.** The outer operation is the one a caller uses to accomplish a task, such as creating a depression. It can use the existing renderer and shared mathematics directly.

| What we observe | What to do |
| --- | --- |
| Three.js already expresses the operation clearly and meets the quality and computation goals | Use it directly. Skip a Sand.js alias that simply forwards the same arguments. |
| A sand task forces callers to reconstruct the same rules or coordinate several general operations | Give the task one descriptive entry point. Implement the sand rules there and reuse the lower-level work that still fits. |
| A measured bottleneck or a reproducible quality defect remains below that entry point | Isolate the cause, change the smallest relevant part and compare it with the unchanged baseline. |

The [Study 01 experiment](research/sand-study-01/inlining/) found no consistent benefit from removing three call layers. Call depth alone is a poor reason to rewrite a working path. Keeping unrelated internals intact also limits the changes we have to reconcile when adopting upstream updates.

### Example · Creating a depression

A scene author wants to place a depression once. The renderer needs its height at many sample positions. These are separate tasks. A **proposed** authoring operation could look like this.

```js
sand.createSandDepression({
  centerX: 564, centerY: 333,
  radiusX: 381, radiusY: 76,
  tilt: 0.155, depth: 78, bankHeight: 14, skew: 0.185
});
```

Using the study’s procedural units, this operation would validate the radii and record the shape once. The terrain loop could then evaluate the existing shared height formula at each sample. The author supplies the shape, while the engine owns sampling. Adding a forwarding function to every sample would leave the author’s task unchanged.

To evaluate this proposal, give fresh agents the same scene to build through each interface. Hold the height formula fixed. Compare first-attempt success and time per accepted build (D2), measure setup and sampling costs separately (D1), and check the resulting heights and renders (D3). The earlier pilot measured edits to existing code. This public API remains untested.

## When to share code

**Allow intentional duplication when removing it would make the behaviour harder to understand, change or verify.** AI can draft similar functions quickly. We still pay for every copy that has to stay consistent.

| Situation | Starting choice | Reconsider when |
| --- | --- | --- |
| A footprint stamps one spot and a rolling stone follows a path | Give each a descriptive entry point | The actions differ only by a value |
| Two footprints differ in depth | Pass a named depth to the same operation | The actions acquire different guarantees |
| Wet and dry sand follow different settling rules | Keep the rules local, even if a few lines repeat | The same correction keeps touching both paths |
| Multiple operations depend on the same unit conversion | Share the conversion and test it once at its source | The operations use different coordinate conventions |
| A proposed base class only forwards calls | Start with direct functions or composition | Multiple implementations need a stable, interchangeable contract |

Interfaces, inheritance and shared libraries have uses beyond reducing typing. An interface can isolate the rendering backend. A shared routine can keep coordinate calculations consistent. Repeated code deserves special attention when a change in one copy would silently make the others wrong.

Test shared mathematics at the implementation level and each public promise at the boundary. For the depth example, check the centre, the unchanged rim and a repeated edit. A short call still needs verification.

## How we will test the philosophy

Treat fewer calls, fewer layers, longer names and more specialised functions as hypotheses. Each can shift complexity elsewhere. A caller can see one function while the engine still traverses many layers.

1. **Write the desired caller code first.** Start from real creation and editing tasks. Give each operation a runnable example and identify what a successful result looks like.
2. **Vary one thing at a time.** Compare positional and named arguments over the same implementation. Separately compare a generic operation and explicit verbs. To test internal layering, hold the public API fixed and give agents maintenance tasks inside the library.
3. **Use fresh agents on matched tasks.** Hold model, tools, documentation access, attempt budget and acceptance checks constant. To isolate the value of examples, vary only example availability in a separate comparison.
4. **Check the output and the effort.** Test the first submission before any repair. Count failed tasks, retries, documentation lookups, tokens and elapsed time. Include a follow-up change that affects one material and another that must apply to every material.

| Dimension | Evidence to keep |
| --- | --- |
| **D1 · Computation usage** | CPU and elapsed time for initial rendering and edits, memory and GPU time where available |
| **D2 · Build simplicity** | First-attempt success, final acceptance, total effort per accepted task and maintenance regressions |
| **D3 · Quality** | Required behaviour, unchanged regions, physical plausibility and visual fidelity under the same camera and lighting |

Use the same set of assigned tasks for each design.

- **First-attempt success** = tasks passing before correction ÷ all assigned tasks. Count timeouts and missing submissions as failures.
- **Cost per accepted task** = total cost across all assignments, including failed attempts and repairs, ÷ tasks accepted within budget. If no tasks pass, report zero acceptances and leave the ratio undefined.

Keep the three dimensions separate so a shorter program cannot hide a slower render or a damaged image.

## Evidence and open questions

The [D1 benchmark](https://github.com/ejacklab/sand.js/blob/ee79c8fbcad7e5c3437e4e9bdab336c9a1b916af/research/sand-study-01/d1/evidence/summary.md) found that skipping off-camera tiles reduced first-render CPU time by a median paired 15.3% across three SwiftShader rounds. All 12 comparison frames matched. That experiment measured rendering work.

The [Study 01 inlining experiment](research/sand-study-01/inlining/) found that V8 already inlined three helpers inside `hollow`. Manually removing three call layers produced no consistent speedup for grid generation or fresh agents editing the scene. A change to all four banks required two edits in the expanded version and one in the shared formula. Whether a simpler public API improves first-attempt performance remains open.

Three studies motivate the proposed comparisons.

- [LibraryDesignBench, §3.4](https://snorkel.ai/pdfs/can-agents-design-libraries-agents.pdf) tested caller-first design, runnable examples and agent feedback together. The combined score improved, but the experiment cannot attribute the gain to one technique.
- [aDSL, §4.3](https://arxiv.org/abs/2608.17975) compared 3D programming interfaces and tested the effect of removing spatial helpers. This motivates testing which coordinate calculations Sand.js can take over.
- [NovelAPIBench, §4.2](https://arxiv.org/pdf/2606.03657) found that concrete examples improved first-attempt API use on unfamiliar Python tasks. We still need to measure that effect in JavaScript.

**Can the agent make the intended change correctly, with less effort, while preserving the behaviour we care about?**
