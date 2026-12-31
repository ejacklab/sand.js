"""Native-footprint direct lobes and independently rasterized multi-sample targets."""
import json
from io import BytesIO
from pathlib import Path
import sys

import numpy as np
from models import source, MAIN, GLINT
from modules.common import replace_once
import replay as es
from capture import sha
from checks import save

W,H = 240,160
PHASE = (0.,.25,.5,.75,1.)
VIEWS = {"near":.75,"middle":1.,"far":1.4}
# Interpolated attributes can undershoot zero on thin triangles. Bound only
# the two inputs to the shared direct term. Values of sunVis above 1 are valid.
SAFE_GLINT = "float glint=5.8*micro*max(sunVis,0.)*pow(max(mat.r,0.),1.3);"
DIAGNOSTIC_SHA = sha(Path(__file__).read_bytes())


def packed(names):
    # Reuse the actual expressions, with one scope per independent result.
    js = source("original")
    prefix = js.split("fragmentShader:"+chr(96))[1].split("float micro=")[0]
    blocks = []
    for i,name in enumerate(names):
        text = source(name).split("vec3 H=normalize(L+V);")[1].split("float sparkle=")[0]
        if name not in ("off", "quad"):  # Quad bounds its own four samples.
            text = replace_once(text, GLINT, SAFE_GLINT)
        blocks.append("{"+text+f" result[{i}]=glint; }}")
    return ("uniform vec3 cameraPosition;\n"+prefix+"vec4 result=vec4(0.);\n"+
            "\n".join(blocks)+"\n gl_FragColor=result; }")


def draw(r,factor,phase,rate,fragment):
    gl = r.gl
    item = r.draws[0]
    # Reset from the same scene matrices on every sample.
    proj,view,eye = r.initial
    full_w,full_h = 3031,1704
    cx,cy = getattr(r,'center',(1850,1200))
    x = round((full_w/2+(cx-full_w/2)/factor-W/2)/2)*2
    y = round((full_h/2+(cy-full_h/2)/factor-H/2)/2)*2
    width = W+int(rate>1)
    w,h = width*rate,H*rate
    p = proj.copy()
    p[0] *= full_w/width
    p[5] *= full_h/H
    p[8] = (2*(x+phase)+width-full_w)/width
    p[9] = (2*y+H-full_h)/H
    item["projection"] = p
    item["eye"] = [q*factor for q in eye]
    item["view"] = view.copy()
    item["view"][14] = view[14]*factor
    r.sizes[0] = [w,h]
    pid = es.program(gl,item["vertex"],fragment)
    r.draw(pid)
    values = np.empty((h,w,4),np.float32)
    gl.glReadPixels(0,0,w,h,es.RGBA,0x1406,es.POINTER(values.ctypes.data))
    gl.glDeleteProgram(pid)
    es.check(gl)
    if not np.isfinite(values).all() or values.min() < -1e-5:
        raise ValueError((factor,phase,rate, np.nanmin(values),np.nanmax(values),np.sum(~np.isfinite(values),axis=(0,1)),np.argwhere(~np.isfinite(values))[:3]))
    r.low = min(r.low,float(values.min()))
    return np.maximum(values[::-1],0.)


def evaluate(r, factor, names):
    fields = {}
    for i in range(0,len(names),4):
        group = names[i:i+4]
        fragment = packed(group)
        motion = np.stack([draw(r,factor,p,1,fragment) for p in PHASE])
        for j,key in enumerate(group):
            fields[key] = motion[:,:,:,j]
    for rate in (4,8):
        data = draw(r,factor,0.,rate,packed(("original","facets")))
        for i,name in enumerate(("ref","crystal")):
            fields[name+str(rate)] = np.stack([
                data[:,round(rate*p):round(rate*p)+rate*W,i].reshape(H,rate,W,rate)
                .mean(axis=(1,3),dtype=np.float64).astype(np.float32) for p in PHASE])
    return fields


def rms(x):
    return float(np.sqrt(np.mean(x*x)))


def metrics(x,target):
    x,target = x.astype(float),target.astype(float)
    bright = target>=.10
    high = x>=.25
    neighbors = sum(high[:,i:i+H-2,j:j+W-2].astype(int)
                    for i in range(3) for j in range(3) if (i,j)!=(1,1))
    isolated = (neighbors==0) & high[:,1:-1,1:-1]
    gain = float(x.sum()/target.sum())
    delta = x-target
    return dict(rms=rms(delta),motion=rms(np.diff(delta,axis=0)),
                raw_motion=rms(np.diff(x,axis=0)),ratio=gain,
                matched=rms(x/gain-target) if gain else None,
                bright=int(bright.sum()),retained=float((x[bright]>=target[bright]*.5).mean()),
                high=int(high.sum()),isolated=int(isolated.sum()),
                false=int((isolated & ~bright[:,1:-1,1:-1]).sum()),
                peak=float(x.max()),p999=float(np.quantile(x,.999)))


def summarize(f):
    ref = f["ref8"]
    rows = {k:metrics(v,ref) for k,v in f.items() if not k.startswith("crystal")}
    rows["dim"] = metrics(.5*f["original"],ref)
    rows["facetsOwn"] = metrics(f["facets"],f["crystal8"])
    rows["crystalConvergence"] = metrics(f["crystal4"],f["crystal8"])
    return rows


def prepare():
    r = es.Replay()
    r.low = 0.
    r.initial = tuple(r.draws[0][k] for k in ("projection","view","eye"))
    gl = r.gl
    gl.glBindFramebuffer(es.FRAME,r.raw[0])
    texture = es.object_id(gl.glGenTextures)
    gl.glBindTexture(es.TEXTURE,texture)
    gl.glTexStorage2D(es.TEXTURE,1,0x8814,*r.sizes[0])
    gl.glFramebufferTexture2D(es.FRAME,es.COLOR,es.TEXTURE,
                              texture,0)
    if gl.glCheckFramebufferStatus(es.FRAME)!=0x8CD5:
        raise ValueError("Need a float framebuffer")
    return r


def main(folder,names=MAIN,tag="motion"):
    r = prepare()
    report = dict(scene=r.scene_sha,driver=r.driver,phase=PHASE,views=VIEWS,
                  diagnostic_sha=DIAGNOSTIC_SHA,
                  sources={n:sha(source(n).encode()) for n in names},results={},files={})
    for view,factor in VIEWS.items():
        f = evaluate(r,factor,names)
        buf = BytesIO()
        np.savez_compressed(buf,**f)
        path = folder/f"{tag}-{view}.npz"
        save(path,buf.getvalue())
        report["files"][path.name] = sha(buf.getvalue())
        report["results"][view] = summarize(f)
        print(view,flush=True)
        for k,row in report["results"][view].items():
            print(k,*[round(row[t],5) if row[t]!=None else "-" for t in
                      ("rms","motion","ratio","matched","retained","false")],flush=True)
    report["minimum_before_clamp"] = r.low
    save(folder/(tag+".json"),(json.dumps(report,indent=2)+"\n").encode())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
