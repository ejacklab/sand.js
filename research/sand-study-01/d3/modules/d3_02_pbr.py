"""Test if a dielectric GGX lobe improves grazing highlights.

Only the direct glint changes. Roughness and F0 are estimates, and the
study's diffuse lighting, sparkle and exposure remain artistic controls.
"""

from .common import replace_once


def apply(source: str, amount: float) -> str:
    return replace_once(
        source,
        "float glint=5.8*micro*sunVis*pow(mat.r,1.3);",
        """// GGX distribution, correlated Smith visibility and Schlick Fresnel.
        float nv=max(dot(N,V),0.), nh=clamp(dot(N,H),0.,1.);
        float roughness=mix(.45,.25,mat.r);
        float alpha=roughness*roughness, a2=alpha*alpha;
        float den=nh*nh*(a2-1.)+1.;
        float D=a2/(3.141593*den*den);
        float gv=light*sqrt(nv*nv*(1.-a2)+a2);
        float gl=nv*sqrt(light*light*(1.-a2)+a2);
        float visibility=.5/max(gv+gl,1e-5);
        float F=.04+.96*pow(1.-clamp(dot(V,H),0.,1.),5.);
        float dielectric=nv>0. ? D*visibility*F*light*sunVis : 0.;
        float glint=mix(5.8*micro*sunVis*pow(mat.r,1.3),dielectric,AMOUNT);"""
        .replace("AMOUNT", repr(float(amount))),
    )
