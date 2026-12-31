"""Follow-ups: real scene rays, horizon stability, close-up scale and lens interactions."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from setup04 import HERE
from checks import save, verified
from measure import WEIGHTS, image, rnd
from variants import code, BETA, CASES, MORE, WEATHER, SINGLE
from terrain import Dunes, FRAG, W, H
from transport import reference, display, grid, samples, BRIGHT, DARK


def color(folder, renderer, names=CASES+MORE, optical_range=15000.):
    # Float terrain output contains linear RGB and radial metres, before tone mapping.
    raw = renderer.capture(FRAG, True)
    if not np.array_equal(raw[:, :, 3], np.load(folder/"distance.npy")):
        raise ValueError("Dune depth mismatch")
    rows, cols = np.mgrid[4:H:8,4:W:8]
    mask = raw[rows,cols,3] < 15000
    i,j = rows[mask],cols[mask]
    view = np.column_stack(((j+.5)/W-.5, (1.-2.*(i+.5)/H-.51)/3.55555556, -np.ones(len(i))))
    view /= np.linalg.norm(view,axis=1)[:,None]
    base = raw[i,j,:3].astype(float)
    distance = raw[i,j,3].astype(float)
    T, air = reference(distance,view,256,optical_range=optical_range)
    _, other = reference(distance,view,128,optical_range=optical_range)
    if np.max(np.abs(other-air)) > 1e-5:
        raise ValueError("Terrain reference has not converged")
    target = display(base*T+air)
    results = {}
    for name in names:
        im = image(folder/f"dunes-normal-{name}.png")[i,j].astype(int)
        delta = im-target
        far = distance>=2500
        results[name] = dict(mae=rnd(np.abs(delta).mean()), max=int(np.abs(delta).max()),
                             far_mae=rnd(np.abs(delta[far]).mean()),
                             far_bias=delta[far].mean(0).round(5).tolist(),
                             far_rgb_mae=np.abs(delta[far]).mean(0).round(5).tolist())
    return dict(rays=len(i),far=int(far.sum()), min_m=rnd(raw[:,:,3].min()),
                max_m=rnd(raw[:,:,3][raw[:,:,3]<15000].max()),
                reference_delta=float(np.max(np.abs(other-air))), results=results)


def heights(gl):
    # Keep the ground render frozen. Move just the absolute altitude of a horizontal
    # analytical test ray and use the very small +/- slope rows to probe stability.
    grid(gl)
    results = {}
    for height in (2.,36.,136.,400.):
        dark, bright = samples(gl,code("dunes","layer",eye_m=height))
        T = (bright-dark)/(BRIGHT-DARK)
        expected = np.exp(-BETA*np.exp(-height/180.)*np.arange(T.shape[1])*5.)
        err = float(np.max(np.abs(T[0]-expected[:,None])))
        if err > 1e-5:
            raise ValueError("Horizontal column mismatch")
        results[str(height)] = dict(T_3km=rnd(T[0,600,1]),max_T_error=err,
                                    limit_difference=float(np.max(np.abs(dark[5]-dark[6]))))
    return results


def lens(folder):
    result = {}
    # Reconstruct the tone curve on the undispersed target as an aligned control.
    # The production lens dither and spatial taps are absent here.
    raw = [np.asarray(Image.open(folder/(key+"-raw.png"))) for key in ("clear","probe50")]
    if not np.array_equal(raw[0][:,:,3],raw[1][:,:,3]):
        raise ValueError("Focus depth changed")
    for key, pix in zip(("clear","probe50"),raw):
        linear = (pix[:,:,:3].astype(np.float32)/255.)**2/.45
        rgb = np.rint(255.*(linear/(1.+linear*np.array([.60,.72,.73],np.float32)))**(1./2.2))
        # Map the same normalized rectangles onto the larger pre-focus target.
        y = rgb @ WEIGHTS
        def patch(x0,x1,y0,y1):
            return y[round(y0*y.shape[0]/1152):round(y1*y.shape[0]/1152),
                     round(x0*y.shape[1]/2048):round(x1*y.shape[1]/2048)]
        hollow = patch(515,770,350,400)
        result[key] = dict(contrast=rnd(patch(515,770,245,285).mean()-hollow.mean()),
                           hollow_std=rnd(hollow.std()))
    return result


def difference(folder, first, second):
    a, b = [image(folder/("dunes-normal-"+n+".png")) for n in (first,second)]
    delta = np.abs(a-b)
    return dict(mae=rnd(delta.mean()), max=int(delta.max()), pixels=int((delta.max(axis=2)>0).sum()))


def main(folder, wave=None):
    for wave_name in ([wave] if wave else ["models","refine","interactions"]):
        for row in json.loads((folder/(wave_name+".json")).read_text())["results"].values():
            for f,digest in row["files"].items():
                verified(folder/f,digest)
    renderer = Dunes((folder/"bed.bin").read_bytes())
    if wave == "simplify":
        results = {}
        for name, (_,metres) in SINGLE.items():
            pair = name.replace("one","directional")
            row = color(folder,renderer,[name,pair],metres)
            row["one_vs_two"] = difference(folder,name,pair)
            results[str(int(metres))] = row
        return results
    if wave == "weather":
        return {str(metres):color(folder,renderer,[name for name,(_,m) in WEATHER.items()
                                                 if m==metres],metres)
                for metres in (5000,50000)}
    field = color(folder,renderer)
    sweep = heights(renderer.gl)
    focus = lens(folder)
    return dict(terrain=field, heights=sweep, before_lens=focus,
                two_vs_four=difference(folder,"directional","four"))


if __name__ == "__main__":
    wave = sys.argv[3].removeprefix("--") if len(sys.argv)>3 else None
    save(Path(sys.argv[2]), (json.dumps(main(Path(sys.argv[1]),wave), indent=2)+"\n").encode())
