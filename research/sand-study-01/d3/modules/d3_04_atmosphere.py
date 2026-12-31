"""Test distant contrast loss in homogeneous air. The near range stays clear.

Beer–Lambert attenuation uses camera distance and a constant airlight color
in scene-linear space. This is a depth cue with no directional scattering.
"""

from .common import replace_once


def apply(source: str, amount: float) -> str:
    output = "gl_FragColor=vec4(sqrt(rgb*.45),"
    return replace_once(source, output, f"""float path=max(length(toEye)-4200.,0.);
        float haze=1.-exp(-float({amount})*.00009*path);
        rgb=mix(rgb,vec3(.27,.23,.195),haze);
        {output}""")
