"""Reviewer's CPU cross-check. Independent slope-space formula and integration rule."""
import json
from math import pi
from pathlib import Path

import numpy as np
from numpy.polynomial.legendre import leggauss


def fresnel(c):
    n = 1.54424
    b = np.sqrt(n*n - 1 + c*c)
    return .5*((b-c)**2/(b+c)**2 + (b-n*n*c)**2/(b+n*n*c)**2)


def masking(c, a, kind):
    t = np.sqrt(1-c*c)/c
    if kind == "ggx":
        return .5*(np.sqrt(1+(a*t)**2)-1)
    if np.isscalar(c) and c == 1:
        return 0.
    b = 1/(a*t)
    inv_g1 = (1+2.276*b+2.577*b*b)/(3.535*b+2.181*b*b)
    return np.maximum(0, np.where(b >= 1.6, 0., inv_g1-1))


def slope(h2, light, view, kind, a):
    tan2 = 1/h2-1
    if kind == "ggx":
        density = 1/(pi*a*a*(1+tan2/(a*a))**2)
    else:
        density = np.exp(-tan2/(a*a))/(pi*a*a)
    g = 1/(1+masking(light, a, kind)+masking(view, a, kind))
    return density*g/(4*view*h2**2)


def audit(data):
    models = json.loads((data/"frames.json").read_text())["variants"]
    report = json.loads((data/"optics.json").read_text())
    # Integrate in cos(theta) and half-azimuth using reflection symmetry.
    z, w = leggauss(220)
    u, weights_phi = leggauss(348)
    light = (z[:, None]+1)/2
    phi = (u[None, :]+1)*pi/2
    weights = pi/2*w[:, None]*weights_phi[None, :]
    for j, view in enumerate(report["cos_view"]):
        dot = light*view + np.cos(phi)*np.sqrt((1-view*view)*(1-light*light))
        vh = np.sqrt((1+dot)/2)
        h2 = (light+view)**2/(4*vh**2)
        values = {
            "baseline": 5.8*h2**58,
            "probe100": slope(h2, light, view, "ggx", .0625)*(.04+.96*(1-vh)**5),
        }
        values["probe50"] = (values["baseline"]+values["probe100"])/2
        for name, settings in models.items():
            if name in values:
                continue
            kind, *args = settings
            if kind == "pair":
                fine, coarse, share = args
                response = (share*slope(h2, light, view, "ggx", fine)
                            + (1-share)*slope(h2, light, view, "ggx", coarse))
            else:
                response = slope(h2, light, view, kind, args[0])
            values[name] = fresnel(vh)*response
        expected = {k: float((v*weights).sum()) for k, v in values.items()}
        error = {k: abs(v-report["results"][k]["integral"][j]) for k, v in expected.items()}
        print(view, "worst", max(error, key=error.get), max(error.values()), "beck15", expected["beck15"])
        if not all(e < .005 for e in error.values()):
            raise ValueError("Angular cross-check failed")


if __name__ == "__main__":
    audit(Path(__file__).resolve().parent/"evidence")
