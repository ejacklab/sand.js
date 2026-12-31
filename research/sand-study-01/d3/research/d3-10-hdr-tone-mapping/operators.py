"""Tone curves from nonnegative linear sRGB to display-linear RGB. See OPERATORS.md."""
import numpy as np


# Columns in the order used by Three.js tonemapping_pars_fragment.glsl.js.
# NumPy RGB samples are row vectors, so multiply them on the right by this layout.
ACES_IN = (
    (.59719, .07600, .02840),
    (.35458, .90834, .13383),
    (.04823, .01566, .83777),
)
ACES_OUT = (
    (1.60475, -.10208, -.00327),
    (-.53108, 1.10813, -.07276),
    (-.07367, -.00605, 1.07602),
)
TO_2020 = (
    (.6274, .0691, .0164),
    (.3293, .9195, .0880),
    (.0433, .0113, .8956),
)
FROM_2020 = (
    (1.6605, -.1246, -.0182),
    (-.5876, 1.1329, -.1006),
    (-.0728, -.0083, 1.1187),
)
AGX_IN = (
    (.856627153315983, .137318972929847, .11189821299995),
    (.0951212405381588, .761241990602591, .0767994186031903),
    (.0482516061458583, .101439036467562, .811302368396859),
)
AGX_OUT = (
    (1.1271005818144368, -.1413297634984383, -.14132976349843826),
    (-.11060664309660323, 1.157823702216272, -.11060664309660294),
    (-.016493938717834573, -.016493938717834257, 1.2519364065950405),
)


def matrix(columns):
    return "mat3(" + ", ".join("vec3" + str(col) for col in columns) + ")"


def glsl(name):
    """Standalone GLSL ES function, including only the selected transform."""
    if name == "original":
        body = "return c/(1.+c*vec3(.60,.72,.73));"
    elif name == "partial":
        body = "return c/(1.+c*mix(vec3(.60,.72,.73),vec3(1.),.75));"
    elif name == "probe":
        body = "return c/(1.+c);"
    elif name == "reinhard":
        body = """float y=dot(c,vec3(.2126,.7152,.0722));
  return clamp(c*((1.+y/16.)/(1.+y)),0.,1.);"""
    elif name == "knee":
        body = """float y=dot(c,vec3(.2126,.7152,.0722));
  vec3 a=c*((1.+y/16.)/(1.+y));
  float peak=max(a.r,max(a.g,a.b));
  float excess=max(peak-.75,0.);
  return peak<=.75 ? a : a*((.75+.25*excess/(.25+excess))/peak);"""
    elif name == "aces":
        body = f"""vec3 x={matrix(ACES_IN)}*c;
  vec3 a=x*(x+.0245786)-.000090537;
  vec3 b=x*(.983729*x+.4329510)+.238081;
  return clamp({matrix(ACES_OUT)}*(a/b),0.,1.);"""
    elif name == "agx":
        body = f"""vec3 wide={matrix(TO_2020)}*c;
  vec3 inset={matrix(AGX_IN)}*wide;
  vec3 x=clamp((log2(max(inset,vec3(1e-10)))+12.47393)/(4.026069+12.47393),0.,1.);
  vec3 x2=x*x, x4=x2*x2;
  vec3 sigmoid=15.5*x4*x2-40.14*x4*x+31.96*x4-6.868*x2*x+.4298*x2+.1191*x-.00232;
  vec3 outset={matrix(AGX_OUT)}*sigmoid;
  vec3 linearRGB=pow(max(outset,vec3(0.)),vec3(2.2));
  return clamp({matrix(FROM_2020)}*linearRGB,0.,1.);"""
    else:
        raise ValueError(f"Unknown tone operator {name!r}")
    return "vec3 tone(vec3 c){\n  " + body + "\n}"


def tone(name, c):
    """Float64 evaluation of the same operator on arrays ending in RGB."""
    c = np.asarray(c, dtype=np.float64)
    if c.shape[-1:] != (3,):
        raise ValueError("Expected (..., 3) RGB")
    if name == "original":
        return c / (1 + c * (.60, .72, .73))
    if name == "partial":
        return c / (1 + c * (.90, .93, .9325))
    if name == "probe":
        return c / (1 + c)
    if name == "reinhard":
        y = (c @ (.2126, .7152, .0722))[..., None]
        return np.clip(c * ((1 + y / 16) / (1 + y)), 0, 1)
    if name == "knee":
        y = (c @ (.2126, .7152, .0722))[..., None]
        a = c * ((1 + y / 16) / (1 + y))
        peak = a.max(axis=-1, keepdims=True)
        excess = np.maximum(peak - .75, 0)
        return a * ((.75 + .25 * excess / (.25 + excess)) / np.maximum(peak, .75))
    if name == "aces":
        x = c @ ACES_IN
        a = x * (x + .0245786) - .000090537
        b = x * (.983729 * x + .4329510) + .238081
        return np.clip((a / b) @ ACES_OUT, 0, 1)
    if name == "agx":
        inset = c @ TO_2020 @ AGX_IN
        ev = np.log2(np.maximum(inset, 1e-10))
        x = np.clip((ev + 12.47393) / (4.026069 + 12.47393), 0, 1)
        sigmoid = np.polyval([15.5, -40.14, 31.96, -6.868, .4298, .1191, -.00232], x)
        linear = np.maximum(sigmoid @ AGX_OUT, 0) ** 2.2
        return np.clip(linear @ FROM_2020, 0, 1)
    raise ValueError(f"Unknown tone operator {name!r}")
