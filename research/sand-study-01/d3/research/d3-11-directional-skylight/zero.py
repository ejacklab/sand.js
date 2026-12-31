"""Bypass the strictly positive plan parser for a zero-fill rendering check."""
from sky import D3,source
from render import replay,compile_pair
from PIL import Image
import numpy as np

r=replay.Replay()
ref=np.array(Image.open(D3.parent/'Sand-Study-01.png').convert('RGB'))
for name in ('original','pilot','gradient','sh','horizon','valley'):
    pid=compile_pair(r,source(name,0))
    pre,rgb=r.capture(pid)
    if name=='original':
        base=pre
    np.testing.assert_array_equal(rgb,ref)
    np.testing.assert_array_equal(pre,base)
    print(name,'raw and focused identical',flush=True)
    r.gl.glDeleteProgram(pid)
