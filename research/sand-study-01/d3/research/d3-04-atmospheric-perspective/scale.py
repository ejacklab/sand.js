"""Measure radial path lengths on the original terrain before the focus pass."""
import ctypes as c
import json
from pathlib import Path
import sys

import numpy as np
from setup04 import HERE
from checks import save
from modules.common import replace_once
import replay as es


def measure():
    renderer = es.Replay()
    gl = renderer.gl
    w,h = renderer.sizes[0]
    # Replace the color attachment only on this temporary diagnostic framebuffer.
    gl.glBindFramebuffer(es.FRAME,renderer.raw[0])
    texture = es.object_id(gl.glGenTextures)
    gl.glBindTexture(es.TEXTURE,texture)
    gl.glTexStorage2D(es.TEXTURE,1,0x8814,w,h)
    gl.glFramebufferTexture2D(es.FRAME,es.COLOR,es.TEXTURE,texture,0)
    if gl.glCheckFramebufferStatus(es.FRAME)!=0x8CD5:
        raise ValueError("Need a float target")
    script = replace_once(renderer.source,"vec4(sqrt(rgb*.45),",
                          "vec4(length(toEye),toEye.y,toEye.z,")
    renderer.draw(renderer.compile(script))
    field = np.empty((h,w,4),np.float32)
    gl.glReadPixels(0,0,w,h,es.RGBA,0x1406,es.POINTER(field.ctypes.data))
    es.check(gl)
    d = field[::-1,:,0].astype(float)
    if not np.isfinite(d).all() or d.min()<=0:
        raise ValueError("Uncovered sample")
    def describe(raw):
        p = np.percentile(raw,[0,50,100])
        return dict(units=p.tolist(),metres=(p/5400).tolist(),
                    above_onset_pct=100.*float((raw>4200.).mean()),
                    T_probe50=np.exp(-.5*.00009*np.maximum(0,p-4200.)).tolist(),
                    T_uniform={str(v):(.05**(p/(5400*v))).tolist() for v in (5000,15000,50000)})
    records = dict(frame=describe(d))
    for key,x0,y0,x1,y1 in [("bank",270,390,650,460),("near",640,860,1040,1020),
                            ("rim",515,245,770,285),("hollow",515,350,770,400),
                            ("shell",1650,120,1950,260)]:
        records[key] = describe(d[round(h*y0/1152):round(h*y1/1152),
                                  round(w*x0/2048):round(w*x1/2048)])
    return dict(scene=renderer.scene_sha,driver=renderer.driver,percentiles=[0,50,100],results=records)


if __name__ == "__main__":
    save(Path(sys.argv[1]),(json.dumps(measure(),indent=2)+"\n").encode())
