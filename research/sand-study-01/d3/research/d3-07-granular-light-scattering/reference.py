"""Diffuse transport between two caps, independent of the full Study 01 captures."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
N, STEP = 21, 1.13
LIGHT = [0, 1, 0]
Y = np.array([.2126, .7152, .0722])
SUN = np.array([2.22, .70, .233])


def scene(blocked):
    z, x = np.indices((N, N))
    top = np.zeros((N, N), np.float32)
    tint = np.empty((N, N, 4), np.uint8)
    tint[:] = [70, 128, 255, 0]
    owner = np.zeros((N, N), np.int32)
    for label, center, color in [(1, 7, [165, 210, 255, 97]), (2, 13, [135, 80, 255, 0])]:
        d = 1-((x-center)/2.6)**2-((z-10)/3.4)**2
        mask = d > 0
        top[mask] = 2.6*(.76*np.sqrt(d[mask])+.24*d[mask])-.32
        owner[mask], tint[mask] = label, color
    if blocked:
        top[:, 10], owner[:, 10] = 3.5, 3
    return top, tint, owner


def material(top, tint):
    dz, dx = np.gradient(top.astype(float), STEP)
    normal = np.stack((-dx, np.ones_like(top), -dz), axis=-1)
    norm = np.linalg.norm(normal, axis=-1)
    normal /= norm[..., None]
    r, g, ao, a = (tint.astype(float)/255).transpose(2, 0, 1)
    w = g-.5
    base = np.stack([1+.26*w, .94-.40*w, .87-.86*w], -1)*(.23+1.74*r[..., None])
    source = base*SUN*(ao*a/.38*(.069+1.04*np.maximum(normal@LIGHT, 0)))[..., None]
    reflectance = .85*np.minimum(1, base/2)
    # Shipped module evaluated at grid vertices, including clamped axial fetches.
    vis = np.pad(a/.38, 3, mode="edge")
    taps = (vis[:-6, 3:-3]+vis[6:, 3:-3]+vis[3:-3, :-6]+vis[3:-3, 6:])*.25
    probe = base*SUN*(ao*.16*np.maximum(0, taps-a/.38))[..., None]
    return normal, norm*STEP**2, source, reflectance, probe


def visible(top, i, j):
    # On the tile triangulation the ray clearance is linear between crossings
    # of integer x, z and x+z. A strict interior penetration blocks the path.
    z, x = np.divmod(i, N)
    v, u = np.divmod(j, N)
    dx, dz = u-x, v-z
    h = top[z, x].astype(float)
    dh = top[v, u]-h
    clear = np.ones(len(i), bool)
    for span in (abs(dx), abs(dz), abs(dx+dz)):
        for k in range(1, int(span.max())):
            ids = np.where((span > k) & clear)[0]
            if not len(ids):
                continue
            t = k/span[ids]
            a, b = x[ids]+dx[ids]*t, z[ids]+dz[ids]*t
            col, row = np.minimum(a.astype(int), N-2), np.minimum(b.astype(int), N-2)
            a, b = a-col, b-row
            q = np.maximum(0, a+b-1)
            y = ((1-a-b+q)*top[row, col]+(a-q)*top[row, col+1]
                 + (b-q)*top[row+1, col]+q*top[row+1, col+1])
            clear[ids] = y <= h[ids]+t*dh[ids]+1e-7
    return clear


def radiosity(top, normal, area, source, rho):
    z, x = np.indices(top.shape)
    p = np.stack([STEP*x, top, STEP*z], axis=-1).reshape(-1, 3)
    n = normal.reshape(-1, 3)
    i, j = np.triu_indices(len(p), 1)
    ray = p[j]-p[i]
    r2 = (ray**2).sum(axis=1)
    front = np.maximum(0, (n[i]*ray).sum(axis=1))
    back = np.maximum(0, -(n[j]*ray).sum(axis=1))
    kernel = front*back/(np.pi*r2**2)
    valid = kernel > 0
    kernel[valid] *= visible(top, i[valid], j[valid])
    f = np.zeros((len(p), len(p)))
    f[i, j] = f[j, i] = kernel
    f *= area.ravel()
    scale = max(1., f.sum(axis=1).max())
    f /= scale
    exchange = f*area.reshape(-1, 1)
    np.testing.assert_allclose(exchange, exchange.T, atol=1e-12)
    assert np.all(f.sum(axis=1) <= 1+1e-12) and np.all((rho >= 0) & (rho < 1))
    bounce = source
    total = np.zeros_like(source)
    for order in range(1, 101):
        bounce = rho*(f@bounce.reshape(-1, 3)).reshape(source.shape)
        if order == 1:
            first = bounce.copy()
        total += bounce
        if bounce.max() < 1e-12:
            break
    else:
        raise ValueError("Diffuse solution did not converge")
    return first, total, dict(bounces=order, normalization=float(scale),
                              max_row_sum=float(f.sum(axis=1).max()))


def candidate(top, tint, owner, mode):
    sparse = (HERE/"transport.js").read_text().replace("function transport(", "function sparse(", 1)
    body = (HERE/"dense.js").read_text()+sparse+"""
const [n,step,h,c,id,mode,light]=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const result=transport(n,n,step,new Float32Array(h),new Uint8Array(c),
                       new Int32Array(id),mode,'dry',light);
process.stdout.write(Buffer.from(result.buffer));"""
    data = [N, STEP, top.ravel().tolist(), tint.ravel().tolist(), owner.ravel().tolist(), mode, LIGHT]
    raw = subprocess.check_output(["node", "-e", body], input=json.dumps(data).encode())
    rgba = np.frombuffer(raw, np.float32).reshape(N, N, 4)
    if not np.isfinite(rgba).all() or (rgba < 0).any():
        raise ValueError("Invalid added transport")
    return rgba[:, :, :3].astype(float)


def case(blocked):
    top, tint, owner = scene(blocked)
    normal, area, source, rho, probe = material(top, tint)
    single, ref, stats = radiosity(top, normal, area, source, rho)
    maps = dict(reference=ref, first=single, disabled=np.zeros_like(ref), probe=probe)
    for mode in ("inside", "bounce", "walk", "dense"):
        maps[mode] = candidate(top, tint, owner, mode)
    return maps, owner == 2, stats


def evaluate():
    rows = {}
    gains = {}
    images = []
    for blocked in (False, True):
        maps, receiver, stats = case(blocked)
        images.append(maps)
        target = maps["reference"][receiver]
        table = {}
        for name, image in maps.items():
            rgb = image[receiver]
            level = float((rgb@Y).mean())
            if not blocked:
                gains[name] = float((target@Y).mean()/level) if level else 1.
            table[name] = dict(mean_Y=level, mean_RGB=rgb.mean(axis=0).tolist(),
                               raw_mae=np.abs(rgb-target).mean(axis=0).tolist(),
                               matched_mae=np.abs(rgb*gains[name]-target).mean(axis=0).tolist())
        rows["blocked" if blocked else "open"] = dict(stats=stats, receiver_pixels=int(receiver.sum()),
                                                      methods=table)
    rows["open_gains"] = gains
    return rows, images


def plate(rows, images, path):
    names = list(images[0])
    sheet = Image.new("RGB", (168+140*len(names), 540), "#1c2530")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=19)
    for i, name in enumerate(names):
        draw.text((232+140*i, 10), name.title(), font=font, anchor="mt")
    for j, title in enumerate(("Open", "Matched", "Blocked")):
        draw.text((18, 116+166*j), title, font=font, anchor="lm")
        receiver = scene(j == 2)[2] == 2
        for i, name in enumerate(names):
            values = images[int(j == 2)][name]
            gain = rows["open_gains"][name] if j == 1 else 1.
            frame = np.rint(255*np.clip(values*gain/.2, 0, 1)**(1/2.2)).astype(np.uint8)
            frame[~receiver] = [46, 58, 71]
            patch = Image.fromarray(frame[6:15, 10:17])
            sheet.paste(patch.resize((126, 162), Image.Resampling.NEAREST), (169+140*i, 38+166*j))
    sheet.save(path, lossless=True)


def digest(path):
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(obs):
    out = Path(obs["out"])
    rows, images = evaluate()
    plate(rows, images, out/"reference.webp")
    (out/"reference.json").write_text(json.dumps(rows, indent=2, allow_nan=False)+"\n")
    return {ext: digest(out/f"reference.{ext}") for ext in ("json", "webp")}


if __name__ == "__main__":
    from srr import run_group, prepare_review

    out = Path(sys.argv[1])
    obs = dict(out=str(out), transport=digest(HERE/"transport.js"), dense=digest(HERE/"dense.js"),
               numpy=np.__version__,
               node=subprocess.check_output(["node", "-v"], text=True).strip())
    record = run_group(out, {"radiosity": (sys.modules[__name__], obs)})
    for ext, sha in record["radiosity"].result.items():
        if digest(out/f"reference.{ext}") != sha:
            raise ValueError("Reference changed. Use a fresh state folder.")
    print(prepare_review(out, "radiosity", record, required={"radiosity"},
                         instructions="Verify reference.json and reference.webp against REFERENCE.md."))
