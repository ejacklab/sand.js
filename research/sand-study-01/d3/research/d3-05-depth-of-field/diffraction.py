"""Sensitivity of the focused grain to a diffraction-limited circular pupil."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.signal import fftconvolve
from scipy.special import j1
from srr import prepare_review, run_group

from run import environment
import aperture
import build
import closeup

# The shared GLES harness has a namesake gallery. Select this study's export helper.
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gallery import plate
from score import compare, gradient, Y
from trials import digest

# Study 01 magnification example only. Millimetres throughout.
PITCH_MM = 36/2048
WAVELENGTH_MM = 550e-6
F_NUMBER = 32


def kernel(working, half, samples=8):
    # Average the intensity over square output pixels, then normalize the retained support.
    v = (np.arange((2*half+1)*samples)+.5)/samples-half-.5
    t = np.hypot(v[:,None],v[None,:])*np.pi*PITCH_MM/(WAVELENGTH_MM*working)
    beam = np.divide(2*j1(t),t,out=np.ones_like(t),where=t!=0)**2
    k = beam.reshape(2*half+1,samples,2*half+1,samples).mean(axis=(1,3))
    k /= k.sum()
    if not np.isclose(k.sum(),1) or not np.allclose(k,k[::-1,::-1]) or np.min(k)<0:
        raise ValueError("Asymmetric or unnormalized point response")
    return k


def check(obs):
    folder = Path(obs["output"])
    params = obs["lens"]
    aperture.t.init_gl()
    config = aperture.setup()
    accum = np.zeros((2,1152,2048,3),np.float32)
    for i,d in enumerate(aperture.pupil(params["radius"],32)):
        accum[i//16] += aperture.draw(config,*closeup.projection(d,params["focus"]))
    average = accum.sum(axis=0)/32
    path = folder/"geometry.png"
    Image.fromarray(aperture.display(average)).save(path)
    if digest(path)!=params["reference"]["hash"]:
        raise ValueError("Grain view differs from the matched 32-view render")
    working = F_NUMBER*(1+params["magnification"])
    # Central 384 x 224. Include enough real image on every side for convolution.
    tiles = {"geometry":aperture.display(average[464:688,832:1216])}
    for half in (16,32):
        pad = average[464-half:688+half,832-half:1216+half]
        radiance = fftconvolve(pad,kernel(working,half)[:,:,None],mode="valid",axes=(0,1))
        tiles[str(half)] = aperture.display(radiance)
    details = {}
    for name,data in tiles.items():
        patch = data[76:148,156:228]
        y = patch@Y
        details[name] = dict(gradient=gradient(y,np.ones_like(y,bool)),contrast=float(y.std()),
                             peak=float(y.max()),change=compare(patch,tiles["geometry"][76:148,156:228]))
    packet = dict(wavelength_nm=550,working_f_number=working,
                  airy_diameter_px=2.44*WAVELENGTH_MM*working/PITCH_MM,
                  sensitivity=compare(tiles["16"],tiles["32"]),patches=details,
                  geometry_sha256=digest(path))
    plate(folder/"diffraction.webp","Grain study    /    Diffraction sensitivity",
          "Same 32 views    ·    550 nm    ·    linear light before tone mapping    ·    native crops",
          ["Geometric model","With ideal diffraction"],
          [("Nominal f/32",[Image.fromarray(tiles[key]) for key in ("geometry","32")])])
    (folder/"diffraction.json").write_text(json.dumps(packet,indent=2,allow_nan=False)+"\n")
    return {file:digest(folder/file) for file in ("geometry.png","diffraction.json","diffraction.webp")}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("closeup",type=Path)
    cli.add_argument("state",type=Path)
    args = cli.parse_args()
    folder = args.state.resolve()
    lens = json.loads((args.closeup/"closeup.json").read_text())
    if lens["reference"]["hash"]!=digest(args.closeup/"reference.png"):
        raise ValueError("Changed close-up")
    files = [Path(f) for f in ("diffraction.py","aperture.py","closeup.py","gallery.py","score.py",
                                "build.py","trials.py","run.py")]
    files += [build.NATIVE/"terrain.py",build.D3.parent/"study.js",build.D3/"modules/common.py",
              build.D3/"modules/d3_03_planar_reflection.py"]
    obs = dict(output=str(folder),lens=lens,environment=environment(),
               files={p.name:digest(p) for p in files})
    for record in folder.glob("diffraction-????????????????.json"):
        if json.loads(record.read_text())["inputs"]["observations"]!=obs:
            raise ValueError("Use fresh state for changed optics")
    result = run_group(folder,{"diffraction":(sys.modules[__name__],obs)})
    for name,expected in result["diffraction"].result.items():
        if digest(folder/name)!=expected:
            raise ValueError("Altered evidence")
    print(prepare_review(folder,"diffraction",result,required={"diffraction"},
        instructions="Check the [grain](diffraction.webp) and [energy and sensitivity](diffraction.json)."))
