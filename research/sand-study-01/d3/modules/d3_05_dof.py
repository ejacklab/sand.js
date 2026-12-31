"""Test whether depth-aware weights reduce blur leaking across hollow edges.

Keep the original focus controls, radius and 52 taps. The single cached
depth layer cannot reconstruct hidden surfaces or full foreground bokeh.
"""

from .common import replace_once


def apply(source: str, amount: float) -> str:
    source = replace_once(source, "vec3 sum=vec3(0.);", "vec3 sum=vec3(0.); float total=0.;")
    source = replace_once(source, """vec3 s=texture2D(raw,p+offset).rgb;
          sum+=s*s;""", f"""vec4 tap=texture2D(raw,p+offset);
          // Alpha stores depth in 8 bits. Taper across one to four depth steps.
          float edge=smoothstep(1./255.,4./255.,abs(tap.a-a));
          float weight=1.-float({amount})*edge;
          sum+=weight*tap.rgb*tap.rgb;
          total+=weight;""")
    return replace_once(source, "vec3 c=sum/(.45*float(samples));", """vec3 center=texture2D(raw,p).rgb;
        vec3 c=(total>1.e-5 ? sum/total : center*center)/.45;""")
