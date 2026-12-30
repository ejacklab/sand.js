# Sand.js research · 01

**Question** — Which parts of Three.js could we specialize for realistic sand, and how would we know the fork helped?

This investigation covers selected paths in [Sand.js at 11b0b57](https://github.com/ejacklab/sand.js/tree/11b0b57c5c96911f690450b8078d8d8de0fd23da), Three.js 0.188.0. The S02 experiment measures upload requests. Device speedups remain untested.

[Upload experiment](upload.md) · [Reproduction script](upload.mjs) · [Recorded results](results.json)

## Visual studies

[Sand study 01 · Low sun](sand-study-01/) records a procedural Three.js beach scene and its 2048 × 1152 render. It includes the editable source, a standalone focus demo and observations on computation, build simplicity for AI agents and quality.

[Does removing three calls make Sand.js faster?](sand-study-01/inlining/) connects a V8 compiler trace with terrain timings, 15 fresh-agent builds and image comparisons.

## How a frame reaches the GPU

In [WebGLRenderer](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/WebGLRenderer.js#L1721-L1743), the renderer walks the scene and optionally sorts render lists. During [traversal](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/WebGLRenderer.js#L1884-L1997), visible meshes pass a frustum test unless culling is disabled. [WebGLObjects](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/webgl/WebGLObjects.js#L3-L41) tracks geometry updates per frame. [WebGLAttributes](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/webgl/WebGLAttributes.js#L75-L139) can merge buffer update ranges. Its [version check](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/webgl/WebGLAttributes.js#L187-L217) allows unchanged buffers to be reused.

[WebGLPrograms](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/webgl/WebGLPrograms.js#L396-L446) builds program cache keys from material and renderer settings. The renderer [submits draws](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/WebGLRenderer.js#L1340-L1366) with paths for batching and instancing. A single terrain mesh can still be expensive if its attributes change everywhere or its shader is costly per pixel.

The common [Renderer](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/common/Renderer.js#L3495-L3514) also dispatches computation through a backend and [delegates drawing](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/common/Renderer.js#L4316). This is a separate path from the WebGLRenderer texture helper tested here. Its measured call counts cannot be generalized to WebGPU.

## Eight opportunities

The ratings below are initial judgments about potential. Each section identifies a test that could change that judgment.

### S01 · Sand data representation — very high

A regular grid encodes horizontal coordinates in the sample index. Try reconstructing positions and UVs from the grid and deriving normals from adjacent heights. For 1,024 × 1,024 samples, each Float32 component costs 4 MiB.

| Stored attributes | MiB |
| --- | ---: |
| XYZ positions + XYZ normals + UVs | 12 + 12 + 8 = 32 |
| Float32 height alone | 4 |
| Float16 height alone | 2 |

Theoretical attribute reduction for Float16 is 1 − 2/32 = 93.75%. Total memory also includes indices, solver buffers, textures and temporary storage. Measure peak allocations, reconstruction time and elevation error, especially for shallow tracks. A single height cannot describe overhangs or airborne grains. Test local particles where a heightfield fails and use material detail for distant grains.

### S02 · Local GPU updates — high

[WebGLTextures](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/webgl/WebGLTextures.js#L854-L961) merges compatible ranges within rows and submits one row per remaining range. For a 64 × 64 patch the [experiment](upload.md) recorded 64 calls. Compare a stock partial upload with a rectangular upload at equal precision. Consider a renderer change only if the stock alternatives leave a measurable bottleneck.

### S03 · Local surface normals — high

[BufferGeometry.computeVertexNormals](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/core/BufferGeometry.js#L1018-L1105) traverses the indexed triangles and normalizes the output when called. A 64 × 64 patch covers 0.390625% of a 1,024² grid before adding neighboring samples. Compare full recomputation, local updates with a one-cell border for immediate neighbors, and shader-derived slopes. Check normal angle errors against the reference and inspect seams under grazing light. The renderer does not force a full recalculation on each tap.

### S04 · Adaptive geometry — very high

Compare a fixed mesh with near-field grains, local contact particles, displaced terrain at intermediate distances and coarse distant dunes. Reuse instancing and batching first. Replay a camera approach and retreat across a persistent track. Record triangles, frame times, visible transitions and material lost or duplicated during resolution changes.

### S05 · Sand shading — high

The [physical vertex shader](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/shaders/ShaderLib/meshphysical.glsl.js#L33-L44) processes normals before [displacement](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/shaders/ShaderChunk/displacementmap_vertex.js#L1-L7). Check that lighting follows deformed slopes. Compare stock [normal mapping and lighting](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/shaders/ShaderLib/meshphysical.glsl.js#L194-L205) with a sand shader under fixed moonlight. Vary grain size, orientation, mineral color, packing and moisture independently. Inspect sparse glints, micro-shadows, compressed tracks and temporal shimmer. Compare compiled variants and GPU time before deleting material features.

### S06 · GPU granular simulation — very high

Prototype contact → active cells → displacement → slope relaxation → surface state → normals. Keep state on the GPU where practical. [WebGPUBackend](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/webgpu/WebGPUBackend.js#L1998-L2055) dispatches compute workgroups. [WebGLBackend](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/webgl-fallback/WebGLBackend.js#L915-L936) uses transform feedback on the examined path. Verify solver support separately. Compare CPU and GPU results for mass balance, settling slope, transfer volume and time. Disable Boring Stone’s gradual restoration during conservation tests and evaluate it separately as a game effect.

### S07 · Contact and picking — high

[Mesh.raycast](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/objects/Mesh.js#L352-L435) tests candidate triangles using [vertex attributes](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/objects/Mesh.js#L485-L496). Shader-only displacement can leave CPU picking out of sync. For a rolling stone, query grid cells under its footprint. For an oblique tap ray, traverse intersected cells and refine the first hit. Compare contact position and latency against a mesh built from the same deformed heights. Include steep slopes and tile edges.

### S08 · Specialized render pipeline — unknown

Measure traversal, sorting, state changes and submission after grouping terrain into tiles. Compare stock instancing and batching with a dedicated opaque terrain pass. Only change renderer internals if submission still dominates. Check culling bounds after displacement, shadows, depth and occlusion by the stone. Removing unused features may shrink the bundle without improving frame time.

## How to judge the fork

Use three implementations with the same scene, inputs, camera, lighting, resolution, browser and hardware.

| Group | Implementation | Question |
| --- | --- | --- |
| A | Conventional stock Three.js | What is the starting cost? |
| B | Optimized application on unchanged Three.js | How far do public APIs take us? |
| C | Same application with a targeted engine change | What does the fork add? |

Replay a tap and a rolling stone on desktop first, then Samsung Galaxy S25 Ultra. Record revisions, warm-up, run duration and repeated trials. At matched quality, report median, P95 and P99 frame times. For each percentile, engine gain (%) = 100 × (B time − C time) / B time. Retain negative results. At matched frame budgets, compare recordings with real sand references and report visible artifacts.

Track CPU simulation and render preparation, GPU time where available, allocation estimates, upload calls and bytes, draw calls, visible triangles, mass drift, slope and track shape. Report mobile sustained performance and thermal behavior where measurable. Mark unavailable metrics explicitly.

Keep camera math, context management, resources, shader caching and existing backends as the baseline. Start with representation and local updates. Profile before replacing shared engine systems.
