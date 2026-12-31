"""Test if pixel-scale normal variation helps suppress isolated glint spikes.

Broaden and rescale the study's cosine lobe using local screen derivatives.
This approximates spatial filtering. It provides no temporal accumulation.
"""

from .common import replace_once


def apply(source: str, amount: float) -> str:
    return replace_once(
        source,
        "float micro=pow(max(0.,dot(N,H)),116.);",
        """vec3 nx=dFdx(N), ny=dFdy(N);
        // Average the two tangent variances of a one-pixel box footprint.
        float variance=(dot(nx,nx)+dot(ny,ny))/24.;
        float exponent=116./(1.+116.*variance*AMOUNT);
        // Preserve the cosine-weighted lobe integral as the peak broadens.
        float micro=pow(clamp(dot(N,H),0.,1.),exponent)*(exponent+2.)/118.;"""
        .replace("AMOUNT", repr(float(amount))),
    )
