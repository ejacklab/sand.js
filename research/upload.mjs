import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';

const source = readFileSync(new URL('../src/renderers/webgl/WebGLTextures.js', import.meta.url), 'utf8').replaceAll('\r\n', '\n');
const blob = createHash('sha1').update('blob ' + Buffer.byteLength(source) + '\0' + source).digest('hex');
assert.equal(blob, 'b111aafd89ae6aad10718827da571b069955871e', 'Use the pinned r188 source');
const helpers = source.split('\n').slice(853, 961).join('\n');
const results = [];
for (const partial of [false, true]) {
  const calls = [];
  const state = {
    getParameter() { return 0; },
    pixelStorei() {},
    texSubImage2D(target, level, x, y, width, height) {
      calls.push([x, y, width, height]);
    }
  };
  // Evaluate only getRow and updateTexture from the verified source file.
  const update = new Function('state', '_gl', helpers + '\nreturn updateTexture;')(state, {});
  const ranges = partial ? Array.from({ length: 64 }, (_, row) => ({
    start: ((480 + row) * 1024 + 480) * 4, count: 64 * 4
  })) : [];
  update({ updateRanges: ranges, clearUpdateRanges() { ranges.length = 0; } },
    { width: 1024, height: 1024, data: new Uint8Array(1024 * 1024 * 4) }, 'RGBA', 'UNSIGNED_BYTE');
  assert.deepEqual(calls, partial
    ? Array.from({ length: 64 }, (_, i) => [480, 480 + i, 64, 1])
    : [[0, 0, 1024, 1024]]);
  const bytes = calls.reduce((sum, [, , w, h]) => sum + w * h * 4, 0);
  assert.equal(bytes, partial ? 16384 : 4194304);
  results.push({ mode: partial ? 'partial' : 'full', calls: calls.length, bytes,
    first: calls[0], last: calls.at(-1) });
}
console.log(JSON.stringify({ blob, results }, null, 2));
