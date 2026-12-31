"""Exercise the generated handlers in Node and time cached interactive refocus in GLES."""
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import numpy as np
from PIL import Image

import build
from gpu import Lens
from score import optical_masks
from trials import KEYS, lens_key


def handlers(script):
    # Execute the actual focus function and bindings, with only the DOM and draw stubbed.
    code = script[script.index("  let point=.352;"):script.index("  terrain.dispose();")]
    events = script[script.index("  canvas.addEventListener"):script.index("  message.hidden")]
    uniforms = next(s for s in script.splitlines() if "const uniforms={raw:" in s)
    test = """
const distance=5400,pitch=.4,cs=Math.sqrt(1-pitch*pitch);
const clamp=x=>Math.min(1,Math.max(0,x));
const window={}, target={}, view={}, lens={}, draws=[];
const THREE={Vector2:class {constructor(x,y){this.set(x,y)} set(x,y){this.x=x;this.y=y}}};
const canvas={getBoundingClientRect:()=>({left:10,top:20,width:800,height:450}),
              addEventListener:(key,fn)=>canvas[key]=fn};
const renderer={render:(v,l)=>{
  if(v!==view||l!==lens)throw Error('unexpected draw');
  draws.push([uniforms.focus.value,uniforms.picked?.value.x,uniforms.picked?.value.y]);
}};
""" + uniforms + code + events + """
canvas.pointerdown({clientX:210,clientY:290});
window.onkeydown({key:'ArrowUp'});
window.onkeydown({key:'ArrowDown'});
window.onkeydown({key:'R'});
canvas.pointerdown({clientX:410,clientY:245});
canvas.ondblclick();
console.log(JSON.stringify(draws));
"""
    draws = json.loads(subprocess.check_output(["node","-e",test],text=True))
    expected = [.352,.60,.56,.60,.352,.50,.352]
    physical = draws[0][1] is not None
    for row,(focus,x,y) in zip(expected,draws,strict=True):
        distance = build.plane(row) if physical else (5400*np.sqrt(.84)-build.distance(row)-3500)/3200
        if not np.isclose(focus,distance,atol=1.e-7,rtol=0):
            raise ValueError("Wrong focus control")
    if physical and (draws[1][1:]!=[.25,.4] or draws[2][1]!=-1 or draws[5][1:]!=[.5,.5]):
        raise ValueError("Tap did not select a cached depth")
    if draws[0]!=draws[4] or draws[0]!=draws[-1]:
        raise ValueError("Reset failed")
    return draws


def run(folder,cache):
    source = build.study()[0]
    raw = np.load(cache/"color.npy")
    lens = Lens(raw)
    records = {}
    for key in KEYS:
        mode,taps = lens_key(key)
        draws = handlers(build.make(source,mode,32,taps))
        lens.use(mode,.352,32,taps)
        lens.draw()
        records[key] = dict(events=draws,ms=[])

    # Rotate order across rounds to avoid making the same method first every time.
    for offset in range(7):
        for key in KEYS[offset:]+KEYS[:offset]:
            mode,taps = lens_key(key)
            lens.use(mode,.352,32,taps)
            records[key]["ms"].append(lens.draw())

    rows = np.linspace(.312,.392,17)
    _,boundary,_ = optical_masks(cache)
    boundary[:20] = boundary[-20:] = False
    boundary[:,:20] = boundary[:,-20:] = False
    for key in KEYS:
        row = records[key]
        mode,taps = lens_key(key)
        delta,curve,latencies = [],[],[]
        edge_steps,edge_curves = [],[]
        previous = last = None
        for y in rows:
            start = perf_counter()
            lens.use(mode,y,32,taps)
            lens.draw()
            latencies.append(round(1000*(perf_counter()-start),3))
            a = lens.read().astype(np.int16)
            if previous is not None:
                diff = a-previous
                delta.append(float(abs(diff).mean()))
                edge_steps.append(float(abs(diff[boundary]).mean()))
                if last is not None:
                    edge_curves.append(float(abs(diff[boundary]-last[boundary]).mean()))
                    curve.append(float(abs(diff-last).mean()))
                last = diff
            previous = a
        lens.use(mode,rows[-1],32,taps)
        lens.draw()
        if not np.array_equal(lens.read(),previous):
            raise ValueError("Stationary focus shimmer")
        lens.use(mode,.352,32,taps,picked=(.25,.4))
        lens.draw()
        click = lens.read()
        lens.use(mode,.352,32,taps)
        lens.draw()
        restored = lens.read()
        baseline = np.asarray(Image.open(folder/key/"352-32.png"))
        if not np.array_equal(restored,baseline):
            raise ValueError(f"{key} did not restore")
        changed = int(np.any(click!=restored,axis=2).sum())
        if mode not in ("off","original","prototype") and not changed:
            raise ValueError("Uniform had no effect")
        row.update(median_ms=float(np.median(row["ms"])),p95_ms=max(row["ms"]),
                   sweep_ms=latencies,step_mae=delta,second_mae=curve,pick_changes=changed,
                   edge_step=edge_steps,edge_second=edge_curves,
                   repeat_exact=True,reset_exact=True)
        print(key,row["median_ms"],max(delta),flush=True)
    return dict(rows=rows.tolist(),records=records,setup_ms=lens.setup_ms)


if __name__=="__main__":
    folder,cache = map(Path,sys.argv[1:])
    result = run(folder,cache)
    (folder/"interaction.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
