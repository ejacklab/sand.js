"""Export a single independent variant as an offline Three.js r188 page."""
import argparse
import json
from pathlib import Path

from setup04 import HERE
from checks import save
from experiment import study
from render import source
from terrain import VERT
from variants import CASES, LANDSCAPES

DRAW = """
const canvas=document.querySelector('#sand');
const renderer=new THREE.WebGLRenderer({canvas,antialias:false,preserveDrawingBuffer:true});
renderer.setSize(1536,864,false);
const {positions,indices,slopes}=bed();
// The study bundles PlaneGeometry but omits the BufferAttribute export.
// Use its base attribute class to preserve Uint32 indices without a JS array copy.
const surface=new THREE.PlaneGeometry(1,1);
const Attribute=Object.getPrototypeOf(surface.attributes.position.constructor.prototype).constructor;
surface.deleteAttribute('normal');
surface.setIndex(new Attribute(indices,1));
surface.setAttribute('position',new Attribute(positions,3));
surface.setAttribute('uv',new Attribute(slopes,2));
const dunes=new THREE.Mesh(surface,new THREE.ShaderMaterial({
  vertexShader:VERTEX, fragmentShader:FRAGMENT, blending:THREE.NoBlending
}));
dunes.frustumCulled=false;
const scene=new THREE.Scene();
scene.add(dunes);
renderer.render(scene,new THREE.PerspectiveCamera());
document.querySelector('#msg').hidden=true;
window.completeStudy=true;
"""


def build(scene, model):
    original, page = study()
    script = source(scene, model, "normal")
    if scene == "dunes":
        draw = DRAW.replace("VERTEX",json.dumps(VERT)).replace("FRAGMENT",json.dumps(script))
        script = (HERE/"scene.cjs").read_text()+draw
        page = page.replace("cursor:crosshair", "cursor:default")
        page = page.replace("Sand.js · Study 01 · Low sun", "Sand.js · D3-04 dunes · "+model)
        page = page.replace("Grazing sunlight on sand. Tap to focus. Double-click or press R to reset.",
                            "Dune ridges under a low sun.")
    return page.replace(original,script,1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene",choices=["study","dunes"])
    parser.add_argument("model",choices=LANDSCAPES)
    parser.add_argument("path",type=Path)
    args = parser.parse_args()
    if args.scene == "study" and args.model not in CASES:
        parser.error("Follow-ups were measured on dunes only")
    args.path.parent.mkdir(parents=True, exist_ok=True)
    save(args.path,build(args.scene,args.model).encode())
