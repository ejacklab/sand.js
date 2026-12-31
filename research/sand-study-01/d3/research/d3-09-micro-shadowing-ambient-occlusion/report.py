"""Regenerate the tables directly from the published measurements."""
from pathlib import Path
from statistics import median
import sys
from measure import load

root = Path(sys.argv[1])
frames = load(root/'frames.json')
sky = load(root/'sky.json')
cost = load(root/'timings.json')
print("""# Measurements

[Decision](README.md) · [How the tests work](METHOD.md) · [Review](VERIFY.md)

## Visibility before artistic shading

Mean absolute error on a 0–1 scale. Interior and belt use different vertices. Matched subtracts the interior mean error. Small sample repeats 256 of the interior vertices at 8192 rays. The scenes column weights the eight fixtures equally, including flat. Rotation is the maximum across scenes of the range of average signed residuals across angles. The final two columns are mean absolute errors at the center over the rotations. The constant uses each case's reference mean. HalfSamples compares the reference to a lower sample count.

| Method | Interior | Matched | Belt | Small sample | Scenes | Rotation | Slit | Wall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |""")
for n in ('original','probe','slopes','horizon','rays','short','dense','lattice','fan','half','constant','halfSamples'):
    s = sky[n]
    nums = [s['real']['mae'],s['real']['matched'],s['realEdge']['mae'],s['convergence']['mae'],s['mae'],
            s['rotation'],*(s['scenes'][k]['center_mae'] for k in ('slit','wall'))]
    print('|',n,'|',' | '.join(f'{v:.5f}' for v in nums),'|')

print("""
## Original focus at 2048 × 1152

Mean and well are raw displayed luma on 0–255. RGB change is mean absolute change from the original across channels. Matched change uses a separate globally matched image. The four ratios use matched luma and are percentages of the respective original. Contrast is rim minus well. Detail is the mean of absolute horizontal and vertical first differences. Sharp contrast uses the no-blur pair. No frame gained any pixels at or below five luma units.

| Run | Mean | Well | RGB change | Matched change | Well detail | Lit detail | Contrast | Sharp contrast |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |""")
for n,r in frames.items():
    f = r['focus']
    a = f['matched']
    o = frames['original']['focus']['matched']
    vals = [f['raw']['mean'],f['raw']['well']['mean'],f['mae'],f['matched_mae'],
            *(100*a[k]['detail']/o[k]['detail'] for k in ('well','lit')),
            100*a['contrast']/o['contrast'],
            100*r['sharp']['matched']['contrast']/frames['original']['sharp']['matched']['contrast']]
    print('|',n,'|',' | '.join(f'{v:.3f}' for v in vals),'|')

print("""
## Work per surface and per draw

All timings in milliseconds. The first three columns are medians of three warmed Node kernel scans at 576 × 640, 1152 × 1280 and 2304 × 2560. The next three quantities describe a separate single instrumented surface generation from the seed. The forms column includes the geometry and minerals. Sun is the pair of scans in one loop. Finish includes occlusion, broad grading and packing. Surface is their total. Draw is the median of three warmed synchronized terrain draws. Lens is the median of five warmed synchronized refocus draws. Lines counts nonblank generated study lines excluding whole-line comments. A dash means no separate kernel benchmark.

| Run | ¼ grid axes | ½ axes | Full | Forms | Sun | Finish | Surface | Draw | Lens | Lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |""")
for n,r in frames.items():
    cells = [f"{median(g['ms']):.1f}" for g in cost[n]['grids']] if n in cost else ['—']*3
    cells += [f'{v:.1f}' for v in (*r['surface_ms'],median(r['terrain_ms']),median(r['focus_ms']))]
    print('|',n,'|',' | '.join(cells),'|',r['lines'],'|')
