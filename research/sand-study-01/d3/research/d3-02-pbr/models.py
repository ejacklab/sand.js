"""Isolated direct-specular edits to Study 01. Widths are slopes, not perceptual roughness."""
from modules import d3_02_pbr
from modules.common import replace_once

ORIGINAL = """float micro=pow(max(0.,dot(N,H)),116.);
        float glint=5.8*micro*sunVis*pow(mat.r,1.3);"""
ENTRY = "void main(){\n        vec3 V=normalize(toEye)"
PEAK_MATCH = (2 / (116 + 2)) ** 0.5
ETA = 1.54424
MODELS = {
    "ggx": ("ggx", PEAK_MATCH),
    "beckmann": ("beckmann", PEAK_MATCH),
    "pair": ("pair", 0.08, 0.24, 0.2998),
    "ggx10": ("ggx", 0.10),
    "beck15": ("beckmann", 0.15),
    "beck11": ("beckmann", 0.11),
}
CONTROLS = ("baseline", "probe50", "probe100", "off")

FRESNEL = """
      float quartzF(float c) {
        const float eta = ETA_VALUE;
        float t = sqrt(1. - (1. - c*c)/(eta*eta));
        float rs = (c - eta*t)/(c + eta*t);
        float rp = (eta*c - t)/(eta*c + t);
        return 0.5*(rs*rs + rp*rp);
      }
"""

# D times height-correlated Smith visibility, including the projected light cosine.
GGX = """
      float ggxResponse(float nl, float nv, float nh, float alpha) {
        float a2 = alpha*alpha;
        float d = 1. + (a2 - 1.)*nh*nh;
        float D = a2/(3.14159265*d*d);
        float gv = nl*sqrt(nv*nv*(1. - a2) + a2);
        float gl = nv*sqrt(nl*nl*(1. - a2) + a2);
        return 0.5*D*nl/(gv + gl);
      }
"""

# Walter et al. eq. 27. Clamp the small overshoot of the fitted G1 curve.
BECKMANN = """
      float beckmannLambda(float cosine, float alpha) {
        float a = cosine/(alpha*sqrt(max(1. - cosine*cosine, 1e-12)));
        if (a >= 1.6) return 0.;
        return max(0., (1. - 1.259*a + 0.396*a*a)/(3.535*a + 2.181*a*a));
      }
      float beckmannResponse(float nl, float nv, float nh, float alpha) {
        float h2 = max(nh*nh, 1e-8);
        float a2 = alpha*alpha;
        float D = exp((h2-1.)/(a2*h2))/(3.14159265*a2*h2*h2);
        float G = 1./(1. + beckmannLambda(nl, alpha) + beckmannLambda(nv, alpha));
        return D*G/(4.*nv);
      }
"""

BODY = """float glint = 0.;
        float nv = dot(N,V);
        if (light > 0. && nv > 0.) {
          float nh = clamp(dot(N,H), 0., 1.);
          float F = quartzF(clamp(dot(V,H), 0., 1.));
          glint = sunVis*F*RESPONSE;
        }"""


def shader(name):
    kind, *args = MODELS[name]
    if kind == "pair":
        fine, coarse, fraction = args
        response = (f"mix(ggxResponse(light, nv, nh, {coarse}),\n"
                    f"                              ggxResponse(light, nv, nh, {fine}), {fraction})")
    else:
        response = f"{kind}Response(light, nv, nh, {args[0]})"
    helpers = FRESNEL.replace("ETA_VALUE", str(ETA)) + (BECKMANN if kind == "beckmann" else GGX)
    return helpers, BODY.replace("RESPONSE", response)


def apply(source, name):
    if name == "baseline":
        return source
    if name in ("probe50", "probe100"):
        return d3_02_pbr.apply(source, 0.5 if name == "probe50" else 1.0)
    if name == "off":
        return replace_once(source, ORIGINAL, "float glint=0.;")
    helpers, body = shader(name)
    changed = replace_once(source, ENTRY, helpers + "      " + ENTRY)
    return replace_once(changed, ORIGINAL, body)
