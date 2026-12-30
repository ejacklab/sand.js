# S02 · What does a single tap upload?

The test isolates [getRow and updateTexture](https://github.com/ejacklab/sand.js/blob/11b0b57c5c96911f690450b8078d8d8de0fd23da/src/renderers/webgl/WebGLTextures.js#L854-L961) from Three.js r188. It models a 64 × 64 dirty patch at (480, 480) on an existing 1,024 × 1,024 RGBA8 texture.

## Reproduce

From the repository root with Node.js (tested on v24.24.0), run

```sh
node research/upload.mjs
```

No dependencies or GPU are required. The script checks the source blob after normalizing line endings, extracts the two helpers and replaces WebGL state with a recorder. It asserts every destination rectangle and expected byte total. Compare stdout with [results.json](results.json). The first and last arrays contain x, y, width and height in pixels. Use the original research revision if the source guard fails after engine changes.

## Observed in the mock

| Input | Calls | Requested payload |
| --- | ---: | ---: |
| Empty range list, full texture | 1 | 4,194,304 bytes |
| 64 ranges of 256 components each | 64 | 16,384 bytes |

The first partial rectangle was (480, 480, 64, 1), the last (480, 543, 64, 1). Each row starts at component offset 4 × ((480 + row) × 1024 + 480). The helper assumes four components per pixel and sets upload height to one for each remaining partial range. Payload is the sum of width × height × 4 bytes. The patch requests 1/256 of the full payload.

## Calculated alternatives, untested

| Proposed upload | Calls | Payload |
| --- | ---: | ---: |
| One RGBA8 rectangle | 1 | 16,384 bytes |
| One R16F height rectangle | 1 | 8,192 bytes |

Combining the RGBA8 rows would remove 63 of 64 calls (98.4375%) at unchanged payload. R16F changes the representation and only applies when one half-precision height is sufficient. It requires a compatible upload path.

The recorder does not execute a driver, check source pixel unpacking, render pixels or time frames. These figures cannot establish FPS, bandwidth or GPU savings. Next compare identical RGBA8 output on a real device, verify the patch and untouched border by readback outside timed runs, then measure submission cost and frame times. Test isolated and scattered patches because enclosing sparse edits in a rectangle can increase payload.
