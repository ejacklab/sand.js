"""Select an isolated sunlight scan. Nothing outside this study string changes."""
from pathlib import Path
import math
import sys

HERE = Path(__file__).resolve().parent
D3 = HERE.parents[1]
PBR = HERE.parent/'d3-02-pbr'
sys.path.extend([str(D3),str(PBR)])
from experiment import study
from modules.d3_12_soft_shadows import apply
from modules.common import replace_once

E = math.atan(.29/math.sqrt(2))
R = math.radians(1919/7200)
END = '  // Multi-scale valley occlusion.'
START = '  // A pair of horizons from the low sun.'
PROBE = '  // Average seven elevations'
PILOT = ('original','probe','half','zero','fine')


def part(js):
    first = PROBE if PROBE in js else START
    return js[js.index(first):js.index(END)]


def source(name):
    js = study()[0]
    if name=='original':
        return js
    if name in ('probe','half','zero','fine'):
        s = apply(js,dict(half=.5,zero=0.).get(name,1.))
        if name=='fine':
            a = part(s)
            b = a.replace('length:7','length:31').replace('<=6','<=30').replace('==6','==30').replace('/6','/30')
            s = replace_once(s,a,b)
        return s
    from methods import scan
    return replace_once(js,part(js),START+'\n'+scan(name,E,R)+'\n')


def observe(js,raw='raw'):
    """Save the pre-byte value of the actual write without altering the RHS."""
    block = part(js)
    left = 'tint[p*4+3]=255*'
    line, = [s for s in block.splitlines() if left in s]
    if not line.endswith(';'):
        raise ValueError('Unrecognized visibility assignment')
    instrumented = line[:-1].replace(left,left+'('+raw+'[p]=')+');'
    return replace_once(js,block,replace_once(block,line,instrumented))
