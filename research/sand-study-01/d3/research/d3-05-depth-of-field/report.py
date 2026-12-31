"""Build the complete comparison tables from the public evidence and the lens sources."""
import argparse
import json
from pathlib import Path
import statistics
import subprocess

import build
from trials import KEYS, lens_key


def table(headings, rows):
    header = [headings,["---"]+["---:"]*(len(headings)-1)]
    return "\n".join("| "+" | ".join(map(str,row))+" |" for row in header+list(rows))


def load(root, file):
    return json.loads((root/(file+".json")).read_text())


def shader_lines(source, name):
    mode,count = lens_key(name)
    frag = build.fragment(build.make(source,mode,32,count))
    text = subprocess.check_output(["cpp","-P","-undef","-nostdinc","-"],input=frag,text=True)
    return sum(bool(row.strip()) for row in text.splitlines())


def document(root):
    frames = load(root,"results")["cases"]
    refs = load(root,"references")
    impulse = load(root,"chart")
    motion = load(root,"interaction")
    shifted = load(root,"phase")["methods"]
    stripes = load(root,"texture")
    source = build.study()[0]
    sections = ["# D3-05 · Full comparison tables",
                "[Decision](README.md) · [Optics](METHOD.md) · [Definitions and reproducibility](VERIFY.md)",
                "## D3 · Interior and boundary error",
                "Each pair is **interior / boundary** mean absolute error in displayed RGB levels (0–255) "
                "against 128 pupil positions. Lower means closer to that geometric camera. "
                "Columns give focus row in thousandths and pupil radius. At radius 12 the two legacy slopes "
                "are reduced to 37.5%. At radius 32 the legacy lenses are unchanged. "
                "A missing count means 32 taps for new lenses. Original and prototype always use 52. "
                "Silhouette, Masked and Filtered add 12 probes. Bounded and Combined add 13. Combined also checks the center texel."]
    rows = []
    for name in KEYS:
        row = [name]
        for case in frames.values():
            values = case["methods"][name]["128"]
            row.append(f'{values["crop"]:.3f} / {values["boundary"]:.3f}')
        rows.append(row)
    sections.append(table(["Lens",*frames],rows))
    sections.extend(["## D3 · Focus, near and far regions at .352 and radius 32",
        "Detail is focused gradient divided by pinhole gradient. Near, far, focus, highlights and margin "
        "are displayed errors. Bias is signed highlight luma minus reference luma. The last columns are "
        "the interior 95th percentile and worst absolute channel difference."])
    rows = []
    for name in KEYS:
        sample = frames["352-32"]["methods"][name]
        value = sample["128"]
        rows.append([name,f'{sample["focus_gradient_ratio"]:.3f}',
                     *[f"{value[k]:.3f}" for k in ("near","far","focus","glints","bias","margin")],
                     int(value["p95"]),value["peak"]])
    sections.append(table(["Lens","Detail","Near","Far","Focus","Highlights","Bias","Margin","p95","Peak"],rows))
    sections.extend(["## D3 · Point response and edge coverage",
        "Energy is relative to one white point. Radius is the second-moment equivalent in pixels. "
        "The ideal geometric radius is 9.637 px and the ideal axis ratio is 1. "
        "CV measures interior noise. Empty and spill are percentages. "
        "Leak is percent white on the dark side of a focused edge. Spread is a linear fraction "
        "with ideal 0.10209. The last column is mean error across the defocused edge."])
    rows = []
    for name in KEYS:
        v = impulse[name]
        rows.append([name,f'{v["energy"]:.4f}',f'{v["rms_equiv_radius"]:.3f}',
                     f'{v["axis_ratio"]:.3f}' if v["axis_ratio"] is not None else "—",
                     f'{v["noise_cv"]:.3f}',*[f"{v[k]*100:.3f}" for k in ("empty_fraction","spill","leak")],
                     f'{v["near_spread"]:.5f}',f'{v["edge_mae"]:.5f}'])
    sections.append(table(["Lens","Energy","Radius","Axis","CV","Empty %","Spill %","Leak %","Spread","Edge"],rows))
    sections.extend(["## D3 · Sampling position and background behind an edge",
        "Shifted edge columns compare against the pinhole across 33 placements at the original cache size. "
        "The other columns measure error against an aperture-integrated sinusoid. Each pair compares a band "
        "near the lip with an unobstructed region. All errors are fractions of white."])
    rows = []
    for name,phase in shifted.items():
        row = [name,f'{phase["mean"]:.5f}',f'{phase["worst"]:.5f}']
        for target in ("methods","partial"):
            pair = stripes[target][name]
            row.append(f'{pair["adjacent"]["mae"]:.5f} / {pair["interior"]["mae"]:.5f}')
        rows.append(row)
    sections.append(table(["Lens","Shift mean","Shift worst","Sharp lip","Partly blurred lip"],rows))
    sections.extend(["## D1 and D2 · Cached draws and refocus motion",
        "Median and nearest-rank p95 use seven warmed synchronized software GLES draws. "
        "Sweep is the median of 17 draws including setup of uniforms. Step and second difference "
        "are means across the sweep in absolute RGB levels, separately for the frame and the boundary band. "
        "The last column counts nonblank lines of the complete active lens fragment after preprocessing. "
        "It excludes the optional decode shader. Source length is sensitive to formatting."])
    rows = []
    for name in KEYS:
        v = motion["records"][name]
        rows.append([name,f'{v["median_ms"]:.2f}',f'{v["p95_ms"]:.2f}',f'{statistics.median(v["sweep_ms"]):.2f}',
                     *[f"{statistics.mean(v[k]):.4f}" for k in ("step_mae","second_mae","edge_step","edge_second")],
                     shader_lines(source,name)])
    sections.append(table(["Lens","Median ms","p95 ms","Sweep ms","Step","Second","Edge step","Edge second","GLSL lines"],rows))
    sections.extend(["## Sensitivity of the reference",
        "Differences are absolute RGB levels over the full frame. Halves use disjoint deterministic samples. "
        "Seconds sum the costs of individual subviews including readback."])
    rows = []
    for key,case in frames.items():
        lo,hi = refs[key],refs[key+"-128"]
        d = case["reference_difference"]
        rows.append([key,f'{lo["half_mae"]:.3f}',f'{hi["half_mae"]:.3f}',f'{d["mae"]:.3f}',
                     int(d["p95"]),d["peak"],f'{sum(lo["view_ms"])/1000:.2f}',f'{sum(hi["view_ms"])/1000:.2f}'])
    sections.append(table(["Case","Halves of 32","Halves of 128","32 vs 128","p95","Peak","32 views s","128 views s"],rows))
    return "\n\n".join(sections)+"\n"


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evidence",type=Path)
    args = cli.parse_args()
    print(document(args.evidence),end="")
