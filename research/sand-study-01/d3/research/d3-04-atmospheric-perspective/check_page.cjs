// Execute the two scripts from a locally built dune page. Use the bundled Three
// classes for the actual scene and intercept only the draw, without a browser.
'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const scripts = [...fs.readFileSync(0, 'utf8').matchAll(/<script>([\s\S]*?)<\/script>/g)];
assert.equal(scripts.length,2);
const library = vm.compileFunction(scripts[0][1]+'\nreturn THREE;')();
assert.equal(library.REVISION,'188');
const hash = a => createHash('sha256').update(a).digest('hex');
const report = {};
class Recorder {
  setSize(w,h) { report.size = [w,h]; }
  render(scene) {
    assert.equal(scene.children.length,1);
    const {geometry:g,material:m,frustumCulled} = scene.children[0];
    assert.equal(frustumCulled,false);
    assert.equal(m.blending,library.NoBlending);
    const points = g.attributes.position.array, slopes = g.attributes.uv.array;
    assert.equal(g.index.array.constructor,Uint32Array);
    assert.equal(g.index.count,6144002*3);
    assert.equal(g.attributes.position.count,g.attributes.uv.count);
    const bed = createHash('sha256');
    for (const a of [new Uint32Array([points.length,g.index.count]), points, slopes, g.index.array]) {
      bed.update(a);
    }
    report.scene = bed.digest('hex');
    report.fragment = hash(m.fragmentShader);
    report.vertex = hash(m.vertexShader);
  }
}
const status = {};
const context = {THREE:{...library, WebGLRenderer:Recorder}, process:undefined,
                 window:{}, document:{querySelector:() => status}};
vm.compileFunction(scripts[1][1],Object.keys(context))(...Object.values(context));
assert.equal(context.window.completeStudy,true);
assert.equal(status.hidden,true);
console.log(JSON.stringify(report));
