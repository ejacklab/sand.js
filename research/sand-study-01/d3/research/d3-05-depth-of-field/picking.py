"""Compare the actual GLSL tap selector to the visible target sample at every screen center."""
import json
from pathlib import Path
import sys

import numpy as np

import build
from gpu import Lens, program, PREFIX, VERT
from chart import linear_output, read_float, P
from terrain import gl


def measure(cache):
    hit = np.load(cache/"world.npy",mmap_mode="r")
    raw = np.load(cache/"color.npy")
    lens = Lens(raw)
    linear_output(lens)
    source = (build.HERE/"lens.glsl").read_text()
    helper = source[source.index("float axial"):source.index("#ifdef LINEAR_CACHE")]
    select = source[source.index("    if(picked.x"):source.index("    float z0")]
    head = PREFIX+"""
uniform sampler2D raw;
uniform float pupil;
const float projectionPx = 5400.*2048./1672.;
const vec2 frameSize = vec2(2048.,1152.);
""" + helper + """
void main(){
    vec2 picked = gl_FragCoord.xy/frameSize;
    float plane = 0.;
"""
    sample = np.ix_(((np.arange(1152)+.5)*1704/1152).astype(int),
                    ((np.arange(2048)+.5)*3031/2048).astype(int))
    xyz = hit[sample]
    z = 5400-.4*xyz[:,:,1]-np.sqrt(.84)*xyz[:,:,2]
    report = {}
    for name,body in (("bilinear","plane=axial(picked,texture2D(raw,picked).a);"),
                      ("nearest",select)):
        prog = program(VERT,head+body+"displayRGB=vec4(plane);}")
        gl.glUniform1i(gl.glGetUniformLocation(prog,b"raw"),0)
        lens.draw()
        plane = read_float()
        difference = abs(plane-z)
        y,x = np.unravel_index(difference.argmax(),z.shape)
        report[name] = dict(median=float(np.median(difference)),maximum=float(difference.max()),
                            worst_xy=[int(x),int(y)],over_step=int((difference>14.3).sum()),
                            max_radius=float((32*P*abs(1/plane-1/z)).max()))
    if report["nearest"]["over_step"]:
        raise ValueError("Tap is more than one depth step from its selected sample")
    return report


if __name__=="__main__":
    out = Path(sys.argv[1])
    info = measure(Path(sys.argv[2]))
    (out/"picking.json").write_text(json.dumps(info,indent=2)+"\n")
    print(info)
