# Selecting three computation experiments

**Scope** · Sand Study 01 renders a fixed, high-density terrain once and applies a depth-of-field shader when focus changes. The study already instances one tile geometry, caches the first pass and draws on demand. Recommending these again would leave the control unchanged.

## What “popular” means here

I used mentions in five accessible Three.js performance guides as a proxy. I counted a family at most once per guide. This is a small, purposive sample of recommendations. The search terms included performance, culling, pixel ratio, post-processing and scene optimization. They bias the sample toward these topics. There are no developer adoption counts here. The table cannot establish the world's three most popular optimizations.

| Guide | Limit rendering to camera view | Limit pixel ratio | Reduce post-processing cost | Distance LOD | Instance repeated geometry |
| --- | :---: | :---: | :---: | :---: | :---: |
| [Discover Three.js](https://discoverthreejs.com/tips-and-tricks/) | Yes¹ | Yes | Yes | Yes | Yes |
| [iCodeWalker](https://github.com/iCodeWalker/three-js-performance-tips/blob/main/readme.md) | Yes | Yes | Yes | — | Yes |
| [Akshay Pachouri](https://www.akshaypachouri.com/blog/threejs-performance-optimization/) | Yes | Yes | — | Yes | Yes |
| [ChainMagic Studio](https://chainmagic.studio/blog/webgl-threejs-in-production-hard-won-lessons-2026-03-26) | Yes | Yes | Yes | Yes | Yes |
| [Three.js Game Studio](https://github.com/chrislaupama/threejs-game-studio/blob/main/references/debugging-performance.md) | Yes | Yes | Yes | Yes | Yes |
| **Mentions** | **5/5** | **5/5** | **4/5** | **4/5** | **5/5** |

¹ Includes tightening the frustum. Four guides explicitly discuss culling. A dash means no explicit recommendation counted. The categories are broad. The guides do not prescribe the exact constants used here.

After excluding the existing instancing strategy, screen visibility and pixel count were the most frequently mentioned. Post-processing tied with distance-based LOD. Refocusing runs only the post-process, so testing it covers a second user action without changing the terrain mesh density. Distance LOD remains untested.

## How each idea maps to this scene

### A · Visibility culling

[Three.js Frustum](https://threejs.org/docs/pages/Frustum.html) describes rejecting objects outside the camera view. In our [source](../study.js) a single object represents all tiles. Its position buffer describes a unit patch, while a shader displaces it. Simply re-enabling the object's culling does not give per-tile bounds.

The experiment scans the actual minimum and maximum heights of each tile, including the shared border. A tile is discarded only if all eight box corners are outside the same clip plane. The remaining tile IDs preserve their original order in one instanced draw. This also times the extra bounds scan and ID lookup. It targets startup. A moving camera or changing elevations would require updated visibility and bounds.

### B · Render scale

[MDN WebGL guidance](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices#consider_rendering_to_a_smaller_back_buffer) describes reducing the pixel workload. Here the final image stays at 2048 × 1152. Only the offscreen color and depth target changes, from a 1.48 scale to 1.00. For a supported texture size this takes the intermediate raster from 3031 × 1704 to 2048 × 1152, about 54.3% fewer pixels. The CPU still constructs the entire heightfield, and terrain triangle count stays fixed. Check for aliasing and changed grain detail.

### C · Depth-of-field sampling

[AMD FidelityFX](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/depth-of-field/) describes reducing sample work via ring merging, with filtering to manage noise. [Unity's depth-of-field controls](https://docs.unity3d.com/cn/Packages/com.unity.render-pipelines.high-definition%4010.4/api/UnityEngine.Rendering.HighDefinition.DepthOfField.html) expose sample count as a tuning parameter.

The experiment makes one simpler change in the existing spiral blur. Reducing 52 taps to 26 keeps the blur radius and output resolution. Including the depth read, the shader requests 53 or 27 texture lookups per output pixel. This is a fixed tap-count experiment. It does not implement AMD's algorithm. Check for noise, especially in the defocused foreground.

## Comparison rule

The primary resource is browser CPU time for first render in A and B, and for refocusing in C. Compare elapsed time, peak process-tree RSS and output differences alongside it. A lower work count need not reduce CPU time. A single frame match need not generalize beyond this scene, seed and browser.

A candidate never replaces the original automatically. Matched pixels support a like-for-like comparison. Other cases still report resource changes and explicitly flag the visual trade-off. The workflow assigns no subjective score to the image.
