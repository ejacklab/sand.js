"""Isolate storage and Study 01 lens filtering. No GL or display operators."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from srr import run_group, prepare_review

FORMATS = {"sqrt8": (.45, 8), "wide8": (.1125, 8), "sqrt16": (.45, 16),
           "linear16": (0., 16), "linear32": (0., 32)}
LEVELS = (.25, 1., 4.)
BACKGROUND = np.array([.006, .003, .001])
SIDE = 49


def fields():
    y, x = np.indices((SIDE, SIDE))
    unit = (x/(SIDE-1))[..., None]
    base = np.broadcast_to(BACKGROUND, (SIDE, SIDE, 3)).copy()
    point = base.copy()
    point[24, 24] += [16, 6, 1]
    group = point.copy()
    group[23, 26] += [1, 2, 9]
    group[25, 22] += [2, 10, 1]
    minerals = np.array([[6., .3, .08], [.07, 3., .6], [.2, .4, 9.], [4., 2., .3]])
    texture = np.random.default_rng(83704216).uniform(.05, 1., (SIDE, SIDE, 1))
    return dict(gray=unit*np.ones(3), intense=unit*np.full(3, 16.),
                minerals=minerals[np.minimum(3, x//12)], point=point, defocus=point,
                cluster=group, ridge=np.where(x[..., None] < 24, [7., 2., .4], base),
                dim=texture*np.array([.0008, .0004, .00015]))


def kernel(radius):
    # A 25 x 25 local output centered exactly on texel (24,24).
    y, x = np.indices((25, 25))-12
    a = np.mod(np.stack([1024.5+x, 576.5+y, 1024.5+x], -1)*.1031, 1)
    a += (a*(a[..., [1, 2, 0]]+33.33)).sum(-1, keepdims=True)
    angle = np.mod((a[..., 0]+a[..., 1])*a[..., 2], 1)*6.283185
    d = np.stack([np.cos(angle), np.sin(angle)], -1)
    samples = []
    for k in range(52):
        delta = d*radius*np.sqrt((k+.5)/52)
        samples.append(24+np.stack([x, y], -1)*[3031/2048, 1704/1152]
                       + delta*[3031/1672, 1704/940.5])
        d = d @ [[-.73736888, .67549029], [-.67549029, -.73736888]]
    return np.clip(samples, 0, SIDE-1)


def reference(field, uv):
    # Float64 tensor product of tent weights, then average scalar intensities.
    i, j = np.floor(uv).astype(int).transpose(3, 0, 1, 2)
    accum = np.zeros((*i.shape, 3))
    for x in (i, i+1):
        for y in (j, j+1):
            w = (1-abs(uv[..., 0]-x))*(1-abs(uv[..., 1]-y))
            accum += w[..., None]*field[np.minimum(y, SIDE-1), np.minimum(x, SIDE-1)]
    return accum.mean(axis=0)


def store(field, scale, bits):
    src = field.astype(np.float32)
    v = np.sqrt(src*scale) if scale else src
    if bits == 8:
        return np.rint(np.minimum(v, 1)*255)/255
    return v.astype(np.float16 if bits == 16 else np.float32).astype(np.float32)


def sample(tex, uv, scale):
    f = uv.astype(np.float32)
    i, j = f.astype(int).transpose(3, 0, 1, 2)
    u, v = (f-np.floor(f)).transpose(3, 0, 1, 2)
    right, down = np.minimum(i+1, SIDE-1), np.minimum(j+1, SIDE-1)
    row = tex[j, i]*(1-u[..., None])+tex[j, right]*u[..., None]
    other = tex[down, i]*(1-u[..., None])+tex[down, right]*u[..., None]
    result = row*(1-v[..., None])+other*v[..., None]
    if scale:
        result *= result
    return result.sum(axis=0)/((scale or 1)*len(f))


def error(got, ref):
    return float(np.abs(got-ref).sum()/np.abs(ref).sum())


def controls():
    mid = np.array([[[[.5, 0.]]]])
    pair = np.zeros((SIDE, SIDE, 3))
    pair[:, 1] = 1.
    np.testing.assert_allclose(reference(pair, mid), .5)
    np.testing.assert_allclose(sample(pair, mid, 0), .5)
    np.testing.assert_allclose(sample(np.sqrt(pair*.45), mid, .45), .25)
    uv = kernel(3.3)
    flat = np.full_like(pair, .25)
    np.testing.assert_allclose(sample(store(flat, 0, 16), uv, 0), .25)
    np.testing.assert_allclose(reference(flat, uv), .25)
    known = fields()["cluster"]
    ref = reference(known, uv)
    faults = {"clip": np.minimum(known, 1), "extra_gamma": known**(1/2.2),
              "darken": known*.5, "filter_sqrt": np.sqrt(known)}
    errors = {}
    for name, field in faults.items():
        out = sample(field.astype(np.float32), uv, 0)
        if name == "filter_sqrt":
            out = out**2
        errors[name] = error(out, ref)
        if errors[name] <= .001:
            raise ValueError(f"Missed injected fault {name}")
    return errors


def evaluate():
    data, images = {}, {}
    uv = {"sharp": kernel(.52), "blur": kernel(3.3)}
    for label, field in fields().items():
        taps = uv["blur" if label in ("defocus", "cluster", "ridge") else "sharp"]
        data[label] = {}
        prev = {}
        for level in LEVELS:
            raw = level*field
            ref = reference(raw, taps)
            rows = {}
            if level == 1:
                images[label] = {"ref": ref}
            for name, (scale, bits) in FORMATS.items():
                tex = store(raw, scale, bits)
                decoded = tex.astype(float)**2/scale if scale else tex.astype(float)
                got = sample(tex, taps, scale).astype(float)
                if not np.isfinite(got).all() or (got < 0).any():
                    raise ValueError("Invalid accumulated value")
                row = dict(storage_L1=error(decoded, raw), filtered_L1=error(got, ref),
                           max_abs=float(np.abs(got-ref).max()),
                           overflow=int((raw > 1/scale).sum()) if bits == 8 else 0,
                           lost=int(((raw > 0) & (tex == 0)).sum()))
                if label in ("gray", "intense"):
                    ramp = decoded[0, :, 0]
                    if (np.diff(ramp) < 0).any():
                        raise ValueError("Ramp reversed")
                    row["levels"] = int(len(np.unique(ramp)))
                if label in ("point", "defocus", "cluster"):
                    bg = store(level*BACKGROUND, scale, bits)
                    pedestal = sample(np.broadcast_to(bg, field.shape), taps, scale)
                    row["signal_ratio"] = float((got-pedestal).sum()/(ref-level*BACKGROUND).sum())
                if label == "minerals":
                    chroma = lambda x: x/x.sum(axis=-1, keepdims=True)
                    row["chroma_L1"] = float(np.abs(chroma(got)-chroma(ref)).sum(-1).mean())
                if name in prev:
                    row["scale_L1"] = error(got, 4*prev[name])
                    if (got < prev[name]-1e-7).any():
                        raise ValueError("Exposure reversed")
                prev[name] = got
                if level == 1:
                    images[label][name] = got
                rows[name] = row
            data[label][str(level)] = rows
    return data, images


def plate(images, path):
    sheet = Image.new("RGB", (1060, 1260), "#18202A")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=19)
    for i, (label, row) in enumerate(images.items()):
        draw.text((12, 116+151*i), label.title(), font=font, anchor="lm")
        for j, (name, image) in enumerate(row.items()):
            x, y = 110+157*j, 45+151*i
            if not i:
                draw.text((x+72, 20), name, font=font, anchor="mm")
            gain = dict(dim=1000, intense=.1, gray=1, minerals=.2).get(label, 1.)
            # Fixed display transform across each row. No fitted brightness.
            vis = np.rint(255*(gain*image/(1+gain*image))**(1/2.2)).astype(np.uint8)
            sheet.paste(Image.fromarray(vis).resize((150, 150), Image.Resampling.NEAREST), (x, y))
    sheet.save(path, lossless=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(obs):
    faults = controls()
    data, images = evaluate()
    summary = {}
    for name in FORMATS:
        rows = [row[name] for series in data.values() for row in series.values()]
        summary[name] = dict(worst_L1=max(r["filtered_L1"] for r in rows),
                             passed=sum(r["filtered_L1"] <= .001 for r in rows),
                             worst_scale_L1=max(r.get("scale_L1", 0.) for r in rows))
    report = dict(summary=summary, fault_L1=faults, scenes=data)
    out = Path(obs["out"])
    (out/"fixtures.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    plate(images, out/"fixtures.webp")
    return {ext: digest(out/("fixtures."+ext)) for ext in ("json", "webp")}


if __name__ == "__main__":
    import PIL
    out = Path(sys.argv[1])
    obs = dict(out=str(out), numpy=np.__version__, pillow=PIL.__version__, python=sys.version)
    records = run_group(out, {"fixtures": (sys.modules[__name__], obs)})
    for ext, expected in records["fixtures"].result.items():
        if digest(out/("fixtures."+ext)) != expected:
            raise ValueError("Changed evidence. Use fresh output directory.")
    print(prepare_review(out, "fixtures", records, required={"fixtures"},
                         instructions="Verify the numerical controls against FIXTURES.md."))
