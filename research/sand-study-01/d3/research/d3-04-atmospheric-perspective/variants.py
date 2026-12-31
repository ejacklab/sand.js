"""Module 04 only. Each shader starts with the original body and one air insertion."""
from math import isfinite, log, sqrt
from setup04 import HERE
from modules import d3_04_atmosphere as stock
from modules.common import replace_once

OUTPUT = "gl_FragColor=vec4(sqrt(rgb*.45),"
MOR = 15000.
BETA = -log(.05)/MOR
MOLECULE = tuple(13e-6*(550/w)**4 for w in (650, 550, 450))
AMBIENT = (.27, .305, .39)
PHASE_G = .75
ALBEDO = .944
CASES = ("clear", "probe50", "probe100", "uniform", "layer", "directional")
MORE = ("angled", "four")
WEATHER = {"uniform50": ("uniform", 50000.), "angled50": ("angled", 50000.),
           "directional50": ("directional", 50000.), "angled5": ("angled", 5000.),
           "directional5": ("directional", 5000.)}
SINGLE = {"one": ("one", MOR), "one5": ("one", 5000.), "one50": ("one", 50000.)}
LANDSCAPES = CASES + MORE + tuple(WEATHER) + tuple(SINGLE)
SCENES = {
    "study": (5400., .4, (2.22, .70, .233), (1.,.29,-1.), (0.,-.40,-sqrt(.84))),
    "dunes": (1., 136., (2.65,1.85,1.12), (-.68,.34,-.66), (0.,-.51/3.55555556,-1.)),
}


def vec(values):
    return "vec3(" + ", ".join(map(str, values)) + ")"


def airlight(scene, beta=BETA):
    """Gray-extinction controls use a fixed RGB source for the center ray at datum."""
    _, _, sun, light, sight = SCENES[scene]
    mu = sum(a*b for a,b in zip(light, sight))/sqrt(sum(a*a for a in light)*sum(a*a for a in sight))
    hg = (1-PHASE_G**2)/(4*3.14159265*(1+PHASE_G**2-2*PHASE_G*mu)**1.5)
    ray = 3*(1+mu*mu)/(16*3.14159265)
    dust = beta - MOLECULE[1]
    return tuple((dust*ALBEDO*(a+s*hg) + MOLECULE[1]*(a+s*ray))/beta
                 for a,s in zip(AMBIENT, sun))


def code(scene, name, *, eye_m=None):
    if name == "clear":
        return ""
    if name in ("probe50", "probe100"):
        return stock.apply(OUTPUT, .5 if name == "probe50" else 1.).removesuffix(OUTPUT).strip()
    scale, eye, sun, _, _ = SCENES[scene]
    name, optical_range = WEATHER.get(name, SINGLE.get(name, (name,MOR)))
    beta = -log(.05)/optical_range
    dust = beta - MOLECULE[1]
    if eye_m is not None:
        if not isfinite(eye_m) or eye_m < 0:
            raise ValueError("Invalid eye height")
        eye = float(eye_m)
    path = f"float metres = length(toEye) / {scale};"
    if name == "uniform":
        return path + f"""
        float transmission = exp(-{beta} * metres);
        rgb = mix({vec(airlight(scene,beta))}, rgb, transmission);"""
    if name in ("layer", "angled"):
        attenuation = path + f"""
        float u = -toEye.y / ({scale} * 180.);
        float meanDensity = exp(-{eye} / 180.) * (abs(u) < .01
            ? 1.-u*.5+u*u/6. : (1.-exp(-u))/u);
        float transmission = exp(-{beta} * metres * meanDensity);"""
        if name == "layer":
            return attenuation + f"""
        rgb = mix({vec(airlight(scene,beta))}, rgb, transmission);"""
    g = str(PHASE_G).lstrip("0")
    albedo = str(ALBEDO).lstrip("0")
    lighting = f"""
        float cosine = clamp(dot(-V,L), -1., 1.);
        float phaseD = (1.-{g}*{g})/(12.5663706*pow(1.+{g}*{g}-{2*PHASE_G}*cosine, 1.5));
        float phaseR = .059683104*(1.+cosine*cosine);
        vec3 sourceD = {albedo}*({vec(AMBIENT)} + phaseD*{vec(sun)});
        vec3 sourceR = {vec(AMBIENT)} + phaseR*{vec(sun)};
        """
    if name == "angled":
        return attenuation + lighting + f"""vec3 air = mix(sourceD, sourceR, {MOLECULE[1]/beta});
        rgb = mix(air, rgb, transmission);"""
    if name not in ("directional","four","one"):
        raise ValueError(name)
    segment = "metres" if name == "one" else "ds"
    indent = "\n        " if name == "one" else "\n          "
    cell = indent.join((
        "",
        f"float dust = {dust}*exp(-altitude/180.);",
        f"vec3 gas = {vec(MOLECULE)}*exp(-altitude/8000.);",
        "vec3 extinction = gas + dust;",
        "vec3 source = (sourceD*dust + sourceR*gas)/extinction;",
        f"rgb = mix(source, rgb, exp(-extinction*{segment}));",
    ))
    if name == "one":
        return path + lighting + f"float altitude = {eye} - V.y*.5*metres;" + cell
    steps = 2 if name == "directional" else 4
    return path + lighting + f"""float ds = metres/{steps}.;
        for (int i={steps-1}; i>=0; --i) {{
          float altitude = {eye} - V.y*(float(i)+.5)*ds;{cell}
        }}"""


def apply(source, scene, name):
    if name == "clear":
        return source
    body = code(scene, name)
    if scene == "study":
        if name.startswith("probe"):
            return stock.apply(source, .5 if name == "probe50" else 1.)
        return replace_once(source, OUTPUT, body+"\n        "+OUTPUT)
    return replace_once(source, "// AIR", body)
