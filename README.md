# Sand.js

**2027 vision** · Build an open-source browser engine dedicated to simulating and rendering sand. Sand.js is a fork of [Three.js](https://github.com/mrdoob/three.js). We can change the engine itself wherever measurements show that specializing for sand helps.

**Status** · Project inception. The engine still runs upstream Three.js code. The objectives below describe work ahead.

Our [design philosophy](DESIGN.md) is **Clear. Simple. Direct.** We use [selective specialization](DESIGN.md#selective-specialization). Keep Three.js where it fits, implement sand-specific behaviour at the outermost operation that needs it, and use measurements to guide deeper changes.

## What should real sand feel like?

Our first application is [Boring Stone](https://github.com/661818yijack/boring-stone). Picture a dark stone rolling slowly across moonlit volcanic sand. A low ridge builds ahead of it. Grains slip to either side, and the edges of the track settle behind it. As the camera pulls back, the track should remain part of the same landscape.

## 2027 objectives

- **Render sand across scales.** Preserve the appearance of grains, ripples and dunes as lighting and viewing distance change. Watch for flicker and visible jumps in detail during motion.
- **Make contact believable.** Study displacement, accumulation and slope collapse against footage of real sand. Track where displaced material goes. Keep Boring Stone’s gradual surface restoration a separate game effect.
- **Specialize the engine.** Profile simulation, geometry updates, memory traffic and shading. Use those results to decide which Three.js internals to change.
- **Measure the benefit.** Start with desktop browsers, then repeat on a Samsung Galaxy S25 Ultra. Publish the scenes, settings, results and trade-offs so others can reproduce the comparison.

## How will we know it works?

Can Sand.js produce more convincing sand than stock Three.js on the same hardware within the same frame budget?

Start with a tap and a rolling stone. Replay identical inputs with the same camera, lighting, resolution, device and browser. Compare recordings against real sand at matched frame budgets. At matched visual quality, report median and 95th-percentile frame times and memory use. Record both engine revisions and keep results even when the fork shows no advantage.

## Upstream documentation

The packages, examples and badges below belong to Three.js. Its [MIT license](LICENSE) remains in place.

---

# three.js

[![NPM Package][npm]][npm-url]
[![Build Size][build-size]][build-size-url]
[![NPM Downloads][npm-downloads]][npmtrends-url]
[![jsDelivr Downloads][jsdelivr-downloads]][jsdelivr-url]
[![Discord][discord]][discord-url]

#### JavaScript 3D library

The aim of the project is to create an easy-to-use, lightweight, cross-browser, general-purpose 3D library. The current builds only include WebGL and WebGPU renderers but SVG and CSS3D renderers are also available as addons.

[Examples](https://threejs.org/examples/) &mdash;
[Docs](https://threejs.org/docs/) &mdash;
[Manual](https://threejs.org/manual/) &mdash;
[Wiki](https://github.com/mrdoob/three.js/wiki) &mdash;
[Migrating](https://github.com/mrdoob/three.js/wiki/Migration-Guide) &mdash;
[Questions](https://stackoverflow.com/questions/tagged/three.js) &mdash;
[Forum](https://discourse.threejs.org/) &mdash;
[Discord](https://discord.gg/56GBJwAnUS)

### Usage

This code creates a scene, a camera, and a geometric cube, and it adds the cube to the scene. It then creates a `WebGL` renderer for the scene and camera, and it adds that viewport to the `document.body` element. Finally, it animates the cube within the scene for the camera.

```javascript
import * as THREE from 'three';

const width = window.innerWidth, height = window.innerHeight;

// init

const camera = new THREE.PerspectiveCamera( 70, width / height, 0.01, 10 );
camera.position.z = 1;

const scene = new THREE.Scene();

const geometry = new THREE.BoxGeometry( 0.2, 0.2, 0.2 );
const material = new THREE.MeshNormalMaterial();

const mesh = new THREE.Mesh( geometry, material );
scene.add( mesh );

const renderer = new THREE.WebGLRenderer( { antialias: true } );
renderer.setSize( width, height );
renderer.setAnimationLoop( animate );
document.body.appendChild( renderer.domElement );

// animation

function animate( time ) {

	mesh.rotation.x = time / 2000;
	mesh.rotation.y = time / 1000;

	renderer.render( scene, camera );

}
```

If everything goes well, you should see [this](https://jsfiddle.net/w43x5Lgh/).

### Cloning this repository

Cloning the repo with all its history results in a ~2 GB download. If you don't need the whole history you can use the `depth` parameter to significantly reduce download size.

```sh
git clone --depth=1 https://github.com/mrdoob/three.js.git
```

### Change log

[Releases](https://github.com/mrdoob/three.js/releases)


[npm]: https://img.shields.io/npm/v/three
[npm-url]: https://www.npmjs.com/package/three
[build-size]: https://badgen.net/bundlephobia/minzip/three
[build-size-url]: https://bundlephobia.com/result?p=three
[npm-downloads]: https://img.shields.io/npm/dw/three
[npmtrends-url]: https://www.npmtrends.com/three
[jsdelivr-downloads]: https://data.jsdelivr.com/v1/package/npm/three/badge?style=rounded
[jsdelivr-url]: https://www.jsdelivr.com/package/npm/three
[discord]: https://img.shields.io/discord/685241246557667386
[discord-url]: https://discord.gg/56GBJwAnUS
