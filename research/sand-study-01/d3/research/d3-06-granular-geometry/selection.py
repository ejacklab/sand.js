"""Check orientation bias among second members of pairs actually exchanged."""
import json
import subprocess

from run import SEEDS, script_for
from modules.common import replace_once


def exchanges(name, seed):
    code = script_for(name, seed).split("function render(){")[0]
    code = replace_once(code, "seed=a.seed;", """
    if(dx || dy){
      count++;
      if(angle<.6*Math.PI)below++;
    }
    seed=a.seed;""")
    code = replace_once(code, "if(first)throw", """
  console.log(JSON.stringify({count,below,fraction:below/count}));
  return;
  if(first)throw""")
    code = "const document={querySelector:()=>null};let count=0,below=0;\n"+code+"\nmakeSurface();"
    return json.loads(subprocess.check_output(["node", "-"], input=code.encode()))


if __name__ == "__main__":
    print(json.dumps({f"{name}_{seed}":exchanges(name,seed)
                      for seed in SEEDS for name in ("sort","partial","indexed")}, indent=2))
