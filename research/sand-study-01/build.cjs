// Rebuild the offline study using this checkout's Three.js modules.
const fs = require('node:fs');
const path = require('node:path');
const esbuild = require('esbuild');

const read = file => fs.readFileSync(path.resolve(__dirname, file), 'utf8').replaceAll('\r\n', '\n');
const bundle = esbuild.buildSync({
  stdin: {
    contents: "export {WebGLRenderer, DataTexture, RedFormat, FloatType, RGBAFormat, UnsignedByteType, NearestFilter, InstancedBufferGeometry, PlaneGeometry, Mesh, ShaderMaterial, Scene, PerspectiveCamera, OrthographicCamera, WebGLRenderTarget, Vector2, NoBlending, REVISION} from '../../build/three.module.js';",
    resolveDir: __dirname,
    sourcefile: 'lib.js'
  },
  bundle: true,
  minify: true,
  globalName: 'THREE',
  format: 'iife',
  write: false
}).outputFiles[0].text;

fs.writeFileSync(path.join(__dirname, 'Sand-Study-01.html'), `<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sand.js · Study 01 · Low sun</title>
<style>
html,body{margin:0;width:100%;height:100%;overflow:hidden;background:#171412;color:#f6e4cb}
body{display:grid;place-items:center;font:14px system-ui}
canvas{width:min(100vw,177.77778vh);height:auto;display:block;touch-action:none;cursor:crosshair}
#msg{position:absolute;text-align:center;letter-spacing:.04em;padding:10px;pointer-events:none}
</style>
<div id="msg" role="status">Rendering sand…</div>
<canvas id="sand" tabindex="0" aria-label="Grazing sunlight on sand. Tap to focus. Double-click or press R to reset."></canvas>
<script>
/* Bundled Three.js r188 · selected exports
${read('../../LICENSE')} */
${bundle.replace(/<\/script/gi,'<\\/script')}
</script>
<script>
${read('study.js')}
</script>
</html>`)
