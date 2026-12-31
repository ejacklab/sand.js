"""Isolate the air math by replaying the same float terrain input for every draw."""
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

import numpy as np
from PIL import Image
from setup04 import HERE
import replay as es
from checks import save, verified
from terrain import Dunes, FRAG, W, H, OUTPUT
from transport import VERTEX
from variants import code

NAMES = ("clear","probe50","uniform","layer","angled","one","directional","four")
FRAGMENT = """
uniform highp sampler2D field;
void main(){
  vec4 terrain = texelFetch(field,ivec2(gl_FragCoord.xy),0);
  vec3 rgb = terrain.rgb;
  if(terrain.a<15000.){
    vec2 xy = gl_FragCoord.xy/vec2(1536.,864.);
    vec3 V = -normalize(vec3(xy.x-.5,(2.*xy.y-1.-.51)/3.55555556,-1.));
    vec3 toEye = V*terrain.a;
    vec3 L = normalize(vec3(-.68,.34,-.66));
    // AIR
  }
  // OUTPUT
}
"""


def profile(folder):
    rows = {}
    for wave in ("models","refine","simplify"):
        rows.update(json.loads((folder/(wave+".json")).read_text())["results"])
    base = rows["dunes-normal-clear"]
    renderer = Dunes(verified(folder/"bed.bin",base["scene_sha"]))
    if renderer.driver != base["driver"]:
        raise ValueError("Different driver")
    gl = renderer.gl
    field = np.ascontiguousarray(renderer.capture(FRAG,True)[::-1])
    gl.glBindFramebuffer(es.FRAME,renderer.fbo)
    gl.glDisable(0x0B71)
    gl.glDisable(0x0B44)
    gl.glActiveTexture(0x84C0)
    gl.glBindTexture(es.TEXTURE,es.object_id(gl.glGenTextures))
    for mode in (0x2800,0x2801):
        gl.glTexParameteri(es.TEXTURE,mode,0x2600)
    gl.glTexImage2D(es.TEXTURE,0,0x8814,W,H,0,es.RGBA,0x1406,es.POINTER(field.ctypes.data))
    es.check(gl)

    def draw(pid):
        gl.glUseProgram(pid)
        gl.glDrawArrays(4,0,3)
        gl.glFinish()
        es.check(gl)

    programs,results = {},{}
    for name in NAMES:
        row = rows["dunes-normal-"+name]
        if row["scene_sha"]!=renderer.scene_sha or row["driver"]!=renderer.driver:
            raise ValueError("Mismatched capture")
        frag = FRAGMENT.replace("// OUTPUT",OUTPUT).replace("// AIR",code("dunes",name))
        pid = programs[name] = es.program(gl,VERTEX,frag)
        gl.glUseProgram(pid)
        gl.glUniform1i(gl.glGetUniformLocation(pid,b"field"),0)
        draw(pid)
        pixels = np.empty((H,W,4),np.uint8)
        gl.glReadPixels(0,0,W,H,es.RGBA,es.BYTE,es.POINTER(pixels.ctypes.data))
        es.check(gl)
        path = folder/f"dunes-normal-{name}.png"
        verified(path,row["files"][path.name])
        with Image.open(path) as im:
            delta = np.abs(pixels[::-1,:,:3].astype(int)-np.asarray(im.convert("RGB")))
        if delta.max()>1 or delta.mean()>.01:
            raise ValueError(f"Replay diverged for {name}, {delta.max()} max, {delta.mean()} mean")
        results[name] = dict(ms=[],max_code=int(delta.max()),mae=float(delta.mean()))
    for cycle in range(3):
        schedule = NAMES if cycle%2==0 else NAMES[::-1]
        for i in range(len(schedule)):
            for name in schedule[i:]+schedule[:i]:
                start = perf_counter_ns()
                draw(programs[name])
                results[name]["ms"].append(round((perf_counter_ns()-start)*1e-6,4))
    for row in results.values():
        times = row["ms"]
        paired = [x-y for x,y in zip(times,results["clear"]["ms"])]
        row.update(median_ms=round(median(times),4),p95_ms=sorted(times)[ceil(.95*len(times))-1],
                   paired_ms=round(median(paired),4))
    return dict(order=NAMES,driver=renderer.driver,scene=renderer.scene_sha,results=results)


if __name__ == "__main__":
    data = profile(Path(sys.argv[1]))
    save(Path(sys.argv[2]), (json.dumps(data,indent=2)+"\n").encode())
    for name,r in data["results"].items():
        print(name,"median",r["median_ms"],"p95",r["p95_ms"],"paired",r["paired_ms"],
              "max code",r["max_code"])
