// Export the original study's two draws in memory for offline GLES replay.
// Run only with the hash-checked local Study 01 page supplied by replay.py.
const vm = require('node:vm');
const fs = require('node:fs');
const html = fs.readFileSync(0, 'utf8');
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
if (scripts.length !== 2) throw Error('Study scripts changed');
const context = {
  console: {log() {}, error: console.error},
  Math, Float32Array, Uint8Array, performance, window: {}, document: {querySelector: () => ({addEventListener() {}})},
  requestAnimationFrame: callback => callback()
};
const library = vm.compileFunction(scripts[0][1] + '\nreturn THREE;')();
const buffers = [];
function array(a) {
  buffers.push(Buffer.from(a.buffer, a.byteOffset, a.byteLength));
  return {bytes: a.byteLength, type: a.constructor.name};
}
const scene = {draws: []};
class Recorder {
  capabilities = {maxTextureSize: 8192};
  info = {render: {}};
  setSize(w, h) { scene.size = [w, h]; }
  setRenderTarget(target) {
    if (target) scene.target = [target.width, target.height];
  }
  render(world, camera) {
    camera.updateMatrixWorld();
    const {geometry: g, material: m} = world.children[0];
    const u = m.uniforms;
    const draw = {
      vertex: m.vertexShader, fragment: m.fragmentShader,
      projection: camera.projectionMatrix.elements,
      view: camera.matrixWorldInverse.elements, eye: camera.position.toArray(),
      instances: g.instanceCount || 1, index: array(g.index.array)
    };
    this.info.render.triangles = g.index.count / 3 * draw.instances;
    if (u.elevation) {
      for (const key of ['elevation', 'mineral']) {
        const {data, width, height} = u[key].value.image;
        draw[key] = {width, height, ...array(data)};
      }
      draw.cell = u.cell.value;
      draw.start = u.start.value;
    } else {
      draw.position = array(g.attributes.position.array);
      draw.uv = array(g.attributes.uv.array);
      draw.focus = u.focus.value;
    }
    scene.draws.push(draw);
  }
}
context.THREE = {...library, WebGLRenderer: Recorder};
vm.compileFunction(scripts[1][1], Object.keys(context))(...Object.values(context));
if (!context.window.completeStudy || scene.draws.length !== 2) throw Error('Missing study draws');
process.stdout.write(JSON.stringify(scene) + '\n');
for (const b of buffers) process.stdout.write(b);
