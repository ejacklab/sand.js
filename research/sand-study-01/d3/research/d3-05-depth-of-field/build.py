"""Build one interactive offline page directly from the frozen Study 01."""
import argparse
import math
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
D3 = HERE.parents[1]
NATIVE = HERE.parent/"d3-03-planar-reflection"
sys.path[:0] = [str(D3), str(NATIVE)]
from experiment import study
from modules.common import replace_once
from modules.d3_05_dof import apply as prototype

STANDARD = ("off", "original", "prototype", "disc", "bilateral", "layers", "linear", "pyramid", "guard", "selective", "closest", "mixed")

EDGES = ("silhouette", "masked", "filtered", "bounded", "bounded_filter", "combined", "combined_filter")
MODES = STANDARD + EDGES


def distance(row):
    v = (row-.5)*940.5
    return v/(.4+v*math.sqrt(.84)/5400)


def plane(row):
    return 5400-math.sqrt(.84)*distance(row)


def make(source, mode, radius=32, taps=32):
    if mode not in MODES or not 0 <= radius <= 128 or not 1 <= taps <= 256:
        raise ValueError("Invalid lens configuration")
    if mode in ("original", "prototype"):
        script = prototype(source, 1.0) if mode=="prototype" else source
        if radius != 32:
            script = replace_once(script, ".52+abs(a-focus)*",
                                  f".52+{radius/32:.9f}*abs(a-focus)*")
        return script
    start = source.index("        float a=texture2D(raw,p).a;")
    end = source.index("        c=c/(1.+c*",start)
    body = "        float rnd=rand(gl_FragCoord.xy);\n"
    if mode=="off":
        body += "        vec3 s=texture2D(raw,p).rgb; vec3 c=s*s/.45;\n"
        return replace_once(source,source[start:end],body)
    flags = {"disc":"", "bilateral":"#define BILATERAL\n", "layers":"#define LAYERS\n"}
    flags["linear"] = "#define LAYERS\n#define LINEAR_CACHE\n"
    flags["pyramid"] = flags["linear"]+"#define FOOTPRINT\n"
    flags["guard"] = flags["pyramid"]+"#define GUARD\n"
    flags["selective"] = flags["guard"]+"#define SELECTIVE\n"
    flags["closest"] = flags["selective"]+"#define CLOSEST\n"
    flags["mixed"] = flags["closest"]+"#define MIXED\n"
    flags["silhouette"] = ""
    flags["masked"] = "#define MASKED\n"
    flags["filtered"] = flags["masked"]+"#define LINEAR_CACHE\n#define FOOTPRINT\n#define GUARD\n"
    flags["bounded"] = flags["masked"]+"#define BOUNDED\n"
    flags["bounded_filter"] = flags["filtered"]+"#define BOUNDED\n"
    flags["combined"] = flags["bounded"]+"#define MIXED\n"
    flags["combined_filter"] = flags["bounded_filter"]+"#define MIXED\n"
    count = taps//2 if "#define LAYERS" in flags[mode] else taps
    if not count or ("#define LAYERS" in flags[mode] and taps%2):
        raise ValueError("Layered methods need an even number of taps")
    shader = flags[mode]+f"#define TAPS {count}\n"+(HERE/"lens.glsl").read_text()
    if mode in EDGES:
        shader = replace_once(shader, "    float radius = abs(coc);", (HERE/"silhouette.glsl").read_text())
        if mode!="silhouette":
            shader = replace_once(shader,"        float w = 1.;",
                                  "        float candidate = circle(axial(uv,tap.a),plane);\n"
                                  "        float w = 1.-sharpFront*smoothstep(.1,.5,candidate-coc);")
    script = replace_once(source, source[start:end], body+"        vec3 c=gatherLens(p,rnd);\n")
    script = replace_once(script, "      float rand(vec2 p)", shader+"      float rand(vec2 p)")
    script = replace_once(script, "focus:{value:0}",
                          f"focus:{{value:0}},pupil:{{value:{float(radius)}}},picked:{{value:new THREE.Vector2(-1,0)}}")
    script = replace_once(script, "function refocus(y){", "function refocus(y,x=-1){")
    script = replace_once(script, "uniforms.focus.value=(distance*cs-depth-3500)/3200;",
                          "uniforms.focus.value=distance-cs*depth;\n    uniforms.picked.value.set(x,1-point);")
    if "#define LINEAR_CACHE" in flags[mode]:
        block = (HERE/"pyramid.js").read_text()
        block = replace_once(block,"DECODE_SHADER",(HERE/"decode.glsl").read_text())
        start = "  view.add(new THREE.Mesh"
        script = replace_once(script,start,block+start)
    return replace_once(script, "refocus((e.clientY-r.top)/r.height);",
                        "refocus((e.clientY-r.top)/r.height,clamp((e.clientX-r.left)/r.width));")


def fragment(script):
    return re.findall(r"fragmentShader:`([^`]+)`",script)[-1]


def write(folder, mode, radius, taps):
    source,page = study()
    script = make(source,mode,radius,taps)
    subprocess.run(["node","--check"],input=script.encode(),check=True)
    folder.mkdir(parents=True,exist_ok=True)
    path = folder/f"{mode}-{radius}-{taps}.html"
    html = replace_once(page,source,script)
    if path.exists() and path.read_text()!=html:
        raise ValueError("Existing preview differs. Choose a fresh directory.")
    path.write_text(html)
    return path


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    cli.add_argument("mode",choices=MODES)
    cli.add_argument("--radius",type=float,default=32)
    cli.add_argument("--taps",type=int,default=32)
    args = cli.parse_args()
    print(write(args.folder,args.mode,args.radius,args.taps))
