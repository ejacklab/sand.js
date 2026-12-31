"""Test warm diffuse fill near lit grains using four nearby sunlight samples.

This single-scale proxy uses the study's baked light field. It cannot model
light paths through grains or account for barriers between samples.
"""

from .common import replace_once


def apply(source: str, amount: float) -> str:
    source = replace_once(
        source,
        "float ht(ivec2 p)",
        """varying float nearbySun;
      float incident(ivec2 p) {
        return texelFetch(mineral,clamp(p,ivec2(0),textureSize(mineral,0)-1),0).a/.38;
      }
      float ht(ivec2 p)""",
    )
    source = replace_once(
        source,
        "toEye=cameraPosition-pos;",
        """nearbySun=.25*(incident(p+3*x)+incident(p-3*x)+incident(p+3*z)+incident(p-3*z));
        toEye=cameraPosition-pos;""",
    )
    source = replace_once(
        source,
        "fragmentShader:`\n      varying vec4 mat;",
        "fragmentShader:`\n      varying float nearbySun;\n      varying vec4 mat;",
    )
    return replace_once(
        source,
        "gl_FragColor=vec4(sqrt(rgb*.45),",
        """float fill=max(0.,nearbySun-sunVis)*.16*AMOUNT;
        rgb+=base*sun*ao*fill;
        gl_FragColor=vec4(sqrt(rgb*.45),""".replace("AMOUNT", repr(float(amount))),
    )
