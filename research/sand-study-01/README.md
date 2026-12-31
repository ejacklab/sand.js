# Sand study 01 · Low sun

[Open the 2048 × 1152 image](Sand-Study-01.png) · [Standalone WebGL study](Sand-Study-01.html) · [Editable source](study.js)

![Warm grazing light on an elongated impression in coarse sand, with a softly focused foreground](Sand-Study-01.png)

This first visual baseline asks how closely a procedural Three.js surface can reproduce the grain, shadows and shallow focus of a beach photograph. A cleaned photograph guided the composition. The program generates all terrain and material data from code and loads no photographs or external assets.

## View the scene

Download [Sand-Study-01.html](Sand-Study-01.html) using GitHub's **Download raw file** button. Open it locally in a WebGL 2 browser. The first render can take a while on software graphics. Tap higher or lower in the image to focus farther away or closer. The up and down arrows also move the focus. Double-click or press **R** to reset.

## What was built

The study uses Three.js r188 from [the baseline revision](https://github.com/ejacklab/sand.js/tree/4369487646c31c76f112612c2a402fb443e16a6a). It makes no engine changes.

1. Generate a bed with seed `83704216`, irregular elevation noise and four manually placed hollows with raised lips.
2. Stamp 1,032,192 overlapping grain shapes and ten shell accents into a 2304 × 2560 heightfield. Only their exposed surfaces remain. The count describes placement attempts, since one grain can cover another.
3. Estimate shadows from two low sun angles and sample surrounding heights for occlusion. Adjust the lighting locally to match the reference. Custom shaders compute normals, mineral color and glints.
4. Draw 360 instances of one indexed 128 × 128 patch. Three.js reported **11,796,480 submitted terrain triangles**, including degenerate border triangles.
5. Cache the fixed camera view and depth. A 52-sample depth-of-field pass changes focus without drawing the terrain again.

## Three optimization dimensions

| Dimension | Evidence in this study | Still open |
| --- | --- | --- |
| D1 · Computation | The terrain draw count above and a cached focus pass. The test ran in headless Chromium with SwiftShader. | Hardware GPU time, memory, energy, sustained frame rate and phone performance. Console submission time excludes GPU completion. |
| D2 · Build simplicity for AI agents | One editable scene file and one build script. The checked-in HTML runs offline. | Agent effort, retries, token cost and success rate on comparable builds. |
| D3 · Quality | The PNG records the selected render after four visual passes covering hollow contours, grain variation, lighting and focus. | No formal realism score. The hollows and illumination were tuned for this view. |

This is a static appearance study. It does not simulate grain movement, mass conservation or recovery. A fair follow-up comparison would reuse the same camera, seed, resolution and focus while changing one rendering technique at a time.

[Follow-up experiment on function inlining](inlining/) measures what happened when we removed three call layers from the main hollow. It includes the V8 trace, a reproduction script, paired timings and fresh-agent results.

[D3 visual quality experiments](d3/) provide 12 independent Python modules, an agent selection workflow and results from two shadow trials.

## Rebuild and verify

Use Node.js with npm. The original build used Node.js 24.24.0 and esbuild 0.28.2. Run these commands from the repository root. The installation is scoped to the study directory.

```sh
npm install --prefix research/sand-study-01 --no-save --package-lock=false esbuild@0.28.2
node research/sand-study-01/build.cjs
```

[build.cjs](build.cjs) bundles selected exports from the checkout's `build/three.module.js`, the upstream MIT notice and [study.js](study.js). It rewrites the HTML only. The PNG is a separate capture of the initial canvas. To capture another frame, open the HTML, wait for the render, reset focus and save the canvas as a PNG.

The recorded test loaded the standalone file, captured the canvas, changed focus in the foreground and reset it with **R**. The focused image differed and the reset image matched the initial PNG byte-for-byte. A separate rebuild reproduced the standalone HTML byte-for-byte. Browser and graphics driver changes can affect rendered pixels.

| Original file | SHA-256 |
| --- | --- |
| Sand-Study-01.html | `39eaf890831e67228afc02af5fe251329fe314fce642a0fa56da9657f4a1839a` |
| Sand-Study-01.png | `87082f648c85a6d7f7cbb000a40d4e177685457ec3d4e0ee841c6cd0bcb74277` |
