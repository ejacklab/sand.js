"""Sample diagonals as well as axes for valley occlusion. Check for less axial bias without muddying the grains."""
from .common import replace_once


def apply(source: str, amount: float) -> str:
    return replace_once(source, 'shade+=s/(4*r);', f'''const d=Math.round(r/Math.SQRT2), dz=W*d;
          const diag=Math.max(0,top[p+d+dz]-h)+Math.max(0,top[p-d+dz]-h)
                   + Math.max(0,top[p+d-dz]-h)+Math.max(0,top[p-d-dz]-h);
          const axis=s/(4*r), corner=diag/(4*d*Math.SQRT2);
          shade+=axis+{amount}*.5*(corner-axis);''')
