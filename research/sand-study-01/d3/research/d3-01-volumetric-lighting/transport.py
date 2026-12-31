"""Independent float64 shaft test. A long thin ridge spans z across a flat bed."""
import json
import numpy as np

CELL = 1.13
X = np.arange(241) * CELL
FLOOR = -40.
VY = .4
LX = 1 / np.sqrt(2 + .29**2)
LY = .29 * LX
MU = LX * np.sqrt(1-VY**2) - LY*VY
PHASE = (1-.35**2)/(4*np.pi*(1+.35**2-.7*MU)**1.5)
BED = np.full(300, FLOOR)
BED[250:254] = 20.


def smooth(t):
    u = np.clip(t, 0, 1)
    return u*u*(3-2*u)


def column(y):
    u = np.clip(1-y/50, 0, 1)
    return np.maximum(-y, 0)+50*u**3*(1-.5*u)


def visibility(y, mode):
    if mode == "dense":
        # Check every vertex independently. The ridge is invariant along z.
        heights = np.array([np.max(BED[i:]-.29*CELL*np.arange(len(BED)-i))
                            for i in range(len(X))])
    elif mode in ("B", "BC"):
        heights = BED.copy()
        for i in range(len(BED)-2, -1, -1):
            heights[i] = max(BED[i], heights[i+1]-.29*CELL)
        heights = heights[:len(X)]
    else:
        light = np.ones((len(y), len(X)))
        for d in (12, 42, 120):
            i = np.floor((X+LX*d)/CELL+.5).astype(int)
            h = BED[np.minimum(i, len(BED)-1)]
            light *= smooth((y[:, None]+LY*d-h+2)/4)
        return light
    return smooth((y[:, None]-heights+2)/4)


def integrate(mode, amount, steps):
    edges = np.linspace(FLOOR, 50, steps+1)
    y = (edges[:-1]+edges[1:])/2
    mass = np.diff(edges)*(1-smooth(y/50))
    if mode == "A":
        mass = -np.diff(column(edges))
    k = .0011*amount
    tau = k*mass/VY
    through = np.exp(-np.cumsum(tau[::-1])[::-1]+tau)
    weights = -np.expm1(-tau)*through
    if mode in ("C", "BC", "dense"):
        weights *= np.exp(-k*column(y)/LY)
    vis = visibility(y, mode)
    shadow = visibility(y, "dense") < .5
    leaks = ((vis >= .5) & shadow).sum()/shadow.sum()
    return np.exp(-tau.sum()), PHASE*(weights @ vis), leaks


def compare(amount):
    _, reference, _ = integrate("dense", amount, 1024)
    exact = np.exp(-.0011*amount*65/VY)
    rows = {}
    for name in ("probe", "A", "B", "C", "B16", "B32", "BC16", "dense"):
        mode = name.rstrip("0123456789")
        steps = {"BC16": 16, "B16": 16, "B32": 32, "dense": 512}.get(name, 8)
        t, scatter, leaks = integrate(mode, amount, steps)
        error = scatter-reference
        rows[name] = dict(transmission_error=abs(t-exact), false_lit=float(leaks),
                          scatter_mae=np.abs(error).mean(), jump=np.abs(np.diff(error)).max(),
                          lit_error=abs(error[0]))
        if amount == 0:
            assert t == 1 and not scatter.any()
    return rows


if __name__ == "__main__":
    print(json.dumps({a: compare(a) for a in (0, .25, 1)}, indent=2))
