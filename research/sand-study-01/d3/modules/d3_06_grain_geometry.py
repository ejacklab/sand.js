"""Test whether small planar cuts on exposed grain caps break up round highlights.

Keep the same elliptical footprints and random draws. This height field
represents only the upper surface, including the study's larger shell chips.
"""

from .common import replace_once


def apply(source: str, amount: float) -> str:
    return replace_once(
        source,
        "const p=j*W+i, h=orig+rz*(Math.sqrt(d)*.76+d*.24)+.23*(random()-.5);",
        """// Clip the dome in the grain's rotated frame after the footprint test.
        const u=(i-x)*c1+(j-y)*s1, v=(j-y)*c2-(i-x)*s2;
        const dome=Math.sqrt(d)*.76+d*.24;
        const facets=Math.min(dome,.84+.15*u,1.04-.63*Math.abs(v),1.09-.65*u);
        const cap=dome+AMOUNT*(facets-dome);
        const p=j*W+i, h=orig+rz*cap+.23*(random()-.5);"""
        .replace("AMOUNT", repr(float(amount))),
    )
