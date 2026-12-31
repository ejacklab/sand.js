"""Two-plane occlusion and point-spread tests through the built shader, before tone mapping."""
import ctypes as C
import json
import sys
from pathlib import Path

import numpy as np

import build
from gpu import Lens
from terrain import gl, check_gl, texture, RGBA, RGBA32F, FLOAT, FRAMEBUFFER, COLOR, TEXTURE

H, W = 1152, 2048
FOCUS = build.plane(.352)
P = W*5400/1672
NEAR, FAR = 4550., 6670.
CENTERS = [(y,x) for y in (818,884,950,1016) for x in range(90,2000,90)]


def alpha(z):
    v = (.5-(np.arange(H)+.5)/H)*940.5/5400
    return np.rint(255*(z*(np.sqrt(.84)+.4*v[:,None])-3500)/3200).clip(0,255)


def chart():
    z = np.full((H,W),NEAR)
    z[:360,:W//2] = FOCUS
    z[:360,W//2:] = FAR
    z[360:720,W//2:] = FOCUS
    buf = np.zeros((H,W,4),np.uint8)
    buf[:720,:W//2,:3] = 255
    for y,x in CENTERS:
        buf[y,x,:3] = 255
    buf[:,:,3] = alpha(z)
    return buf


def linear_output(lens):
    tex = texture(2,RGBA32F,W,H,RGBA,FLOAT)
    gl.glFramebufferTexture2D(FRAMEBUFFER,COLOR,TEXTURE,tex,0)
    if gl.glCheckFramebufferStatus(FRAMEBUFFER)!=0x8CD5:
        raise ValueError("No float target")
    return tex


def read_float():
    values = np.empty((H,W,4),np.float32)
    gl.glReadPixels(0,0,W,H,RGBA,FLOAT,C.c_void_p(values.ctypes.data))
    check_gl()
    return values[::-1,:,0].copy()


def metrics(data, radius):
    target = radius*P*(1/NEAR-1/FOCUS)
    x = np.arange(-20,20)+.5
    u = np.clip(x/target,-1,1)
    ideal = (np.arccos(u)-u*np.sqrt(1-u**2))/np.pi
    near = data[450:630,1004:1044]
    focused = data[90:270,1004:1044]
    errors = abs(near-ideal)
    patches = np.stack([data[y-20:y+21,x-20:x+21] for y,x in CENTERS])
    psf = patches.mean(axis=0)
    yy,xx = np.mgrid[-20:21,-20:21]
    mass = float(psf.sum())
    if not mass>0 or not np.all(np.isfinite(data)):
        raise ValueError("Invalid chart")
    cov = np.array([[(psf*xx**2).sum(),(psf*xx*yy).sum()],
                    [(psf*xx*yy).sum(),(psf*yy**2).sum()]])/mass
    eigen = np.linalg.eigvalsh(cov)
    inside = (xx**2+yy**2)<(.8*target)**2
    values = patches[:,inside]
    return dict(ideal_radius=target,point_count=len(patches),energy=mass,
                energy_sd=float(patches.sum(axis=(1,2)).std()),
                rms_equiv_radius=float(np.sqrt(2*np.trace(cov))),
                axis_ratio=float(np.sqrt(eigen[0]/eigen[1])) if eigen[1]>0 else None,
                noise_cv=float(values.std()/values.mean()) if values.mean()>0 else None,
                empty_fraction=float((values<1.e-6).mean()),
                spill=float(psf[(xx**2+yy**2)>(target+1)**2].sum()/mass),
                leak=float(focused[:,20:26].mean()),
                far_into_focus=float(1-focused[:,14:20].mean()),edge_mae=float(errors.mean()),
                edge_sd=float(near.std(axis=0).mean()),
                near_spread=float(near[:,20:].mean()),ideal_spread=float(ideal[20:].mean()),
                reversals=int((np.diff(near.mean(axis=0))>.01).sum()),
                edge_profile=near.mean(axis=0).tolist(),ideal_profile=ideal.tolist(),
                point_profile=psf[20].tolist())


def run(modes, out):
    lens = Lens(chart())
    linear_output(lens)
    results = {}
    for key in modes:
        mode,_,count = key.partition("-")
        lens.use(mode,.352,32,int(count or 32),diagnostic=True)
        lens.draw()
        data = read_float()
        results[key] = metrics(data,32)
        print(key,{k: round(v,4) for k,v in results[key].items() if isinstance(v,float)},flush=True)
        np.save(out/(key+".npy"),np.vstack([data[502:578,935:1113],data[775:851,42:220]]))
    (out/"chart.json").write_text(json.dumps(results,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    dest = Path(sys.argv[1])
    dest.mkdir(parents=True,exist_ok=True)
    run(sys.argv[2:] or build.MODES,dest)
