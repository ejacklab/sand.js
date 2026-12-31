"""Lift occluded detail with cool, directional sky fill. Check for a washed-out hollow or blue tint. This approximates indirect light."""
from .common import replace_once


def apply(source: str, amount: float) -> str:
    anchor = 'float sunVis=mat.a/.38; float sunlit=sunVis*(.069+1.04*light);'
    return replace_once(source, anchor, anchor + f'''
        float shaded=1.-smoothstep(.01,.23,sunlit);
        float dome=clamp(.5+.5*N.y,0.,1.);
        sky+={float(amount)}*vec3(.028,.044,.062)*shaded*dome*pow(ao,.80);''')
