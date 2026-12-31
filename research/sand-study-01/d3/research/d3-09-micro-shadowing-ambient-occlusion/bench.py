"""Time the extracted estimate only, without procedural terrain, sunlight, or broad shading."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import build
from capture import sha
from srr import run_group,prepare_review
from srr.checkpoints import digest

METHODS = ('original','probe','slopes','horizon','rays','short','dense','lattice','fan')


def source(name):
    return """
const fs=require('fs'), data=fs.readFileSync(process.argv[1]), step=1.13;
const full=new Float32Array(data.buffer,data.byteOffset,data.byteLength/4);
let top;
function sample(W,H){
"""+build.extract(name)+"""
  let sum=0;
  for(let y=0,p=0;y<H;y++){
    for(let x=0;x<W;x++,p++) sum+=point(x,y,p,top[p]);
  }
  return sum/(W*H);
}
const result=[];
for(const factor of [4,2,1]){
  const W=2304/factor,H=2560/factor;
  top=new Float32Array(W*H);
  for(let y=0;y<H;y++){
    const first=(y+(2560-H)/2)*2304+(2304-W)/2;
    top.set(full.subarray(first,first+W),y*W);
  }
  let mean=sample(W,H);
  const ms=[];
  for(let i=0;i<3;i++){
    const start=performance.now(), value=sample(W,H);
    ms.push(performance.now()-start);
    if(mean!==value || !(value>0 && value<=1)) throw Error('Unstable kernel');
  }
  result.push({W,H,mean,ms});
}
console.log(JSON.stringify(result));
"""


def check(obs):
    return dict(grids=json.loads(subprocess.check_output(['node','-e',source(obs['name']),obs['top']])))


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('state',type=Path)
    cli.add_argument('top',type=Path)
    args = cli.parse_args()
    node = subprocess.check_output(['node','-v'],text=True)
    top = args.top.resolve()
    h = sha(top.read_bytes())
    if h!='8e05831de5a2470eb9f1a2781e3ab9e1cc03aed08cbee130b725c0ce78456962':
        raise ValueError('Unexpected terrain')
    jobs = {n:(sys.modules[__name__],dict(name=n,top=str(top),height=h,node=node,
                                         effective=sha(source(n).encode()))) for n in METHODS}
    items = run_group(args.state,jobs,max_workers=1)
    print(prepare_review(args.state,'cost',items,required=set(jobs),instructions='Check warm CPU scaling separately from the draw.'))
    result = {k:v.result for k,v in items.items()}
    path = args.state/('timings-'+digest(result)[:16]+'.json')
    path.write_text(json.dumps(result,indent=2)+'\n')
    print(path)
