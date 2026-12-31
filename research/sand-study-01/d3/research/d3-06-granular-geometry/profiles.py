"""Measure normalized, jitter-free crowns in isolation using the real stamp body."""
import json
import subprocess
import sys

import numpy as np

from run import script_for, SEEDS
from modules.common import replace_once
from variants import GRAIN


def profiles(name):
    # Capture radii and pre-stamp RNG without disrupting the genuine sequence.
    src = script_for(name, SEEDS[0]).split("function render(){")[0]
    start = src.index(GRAIN)
    stop = src.index("\n  }", start)+4
    test = src[start:stop].replace("function grain(", "function isolate(")
    test = replace_once(test, "const orig=bed[Math.round(y)*W+Math.round(x)]-.32;", "const orig=0;")
    test = replace_once(test, ".23*(random()-.5)", "0")
    test = replace_once(test, "if(h>top[p]){", "if(true){")
    # Use common u,v grid coordinates, retaining physical input radii in any selectors.
    test = replace_once(test, "const c=Math.cos(angle),s=Math.sin(angle), L=Math.max(rx,ry);",
                        "const c=1,s=0,L=8;")
    test = replace_once(test, "const c1=c/rx, s1=s/rx,c2=c/ry,s2=s/ry;",
                        "const c1=1/8,s1=0,c2=1/8,s2=0;")
    src = replace_once(src, GRAIN, GRAIN + """
    if(sample.length===512) throw sample;
    sample.push([seed,rx,ry]);""")
    js = "const document={querySelector:()=>null},sample=[];\n"+src+"""
try{makeSurface()}catch(e){if(e!==sample)throw e;}
function renderCaps(){
  const W=17,H=17,chip=false,tint=new Uint8Array(4*W*H),top=new Float32Array(W*H);
  """+test+"""
  for(const [state,rx,ry] of sample){
    seed=state;
    isolate(8,8,rx,ry,1,0,0,0);
    process.stdout.write(Buffer.from(top.slice().buffer));
  }
}
renderCaps();"""
    raw = subprocess.check_output(["node", "-"], input=js.encode())
    return np.frombuffer(raw, dtype=np.float32).reshape(512, -1)


if __name__ == "__main__":
    ref = profiles("original")
    rows = {}
    for name in ["original", "probe", "shape", *sys.argv[1:]]:
        samples = profiles(name)
        codes = np.rint(samples*255).astype(np.uint8)
        rows[name] = dict(unique=len(np.unique(codes,axis=0)),
                          unchanged=int((codes==np.rint(ref*255)).all(axis=1).sum()),
                          mean_relative_volume=float(samples.sum()/ref.sum()),
                          crown_p10_p50_p90=np.percentile(samples[:,144],[10,50,90]).tolist())
    print(json.dumps(rows, indent=2))
