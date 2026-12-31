"""Recheck the publication, browser screenshots and full-field comparisons."""
import json
from pathlib import Path
import sys

import numpy as np

from publish import build,artifact,rgb,encode
from evidence import read
from checks import save,verified
from capture import sha


def audit(root,out,browser):
    build(root,out)
    obs,data = read(root)
    comparisons = {}
    for n in ('original','probe','disk5'):
        shot = (browser/(n+'.png')).read_bytes()
        a = rgb(shot)[:1152]
        if not np.array_equal(a,rgb(artifact(obs,n,'focus.png'))) or not np.array_equal(a,rgb((out/(n+'.png')).read_bytes())):
            raise ValueError('Browser mismatch '+n)
        comparisons[n] = sha(a.tobytes())
    def raw(name):
        return np.frombuffer(artifact(obs,name,'visibility.f32'),np.float32)
    full = {}
    for name in ('center','adaptive'):
        err = abs(raw(name)-raw('disk5'))
        full[name] = dict(over_tenth=int((err>.1).sum()),max=float(err.max()),mae=float(err.mean()))
    a = raw('center')
    select = (a>0)&(a<1)
    for stride in (-1,1,-2304,2304):
        select |= a!=np.roll(a,stride)
    select[:2304] = select[-2304:] = True
    summary = encode(dict(rgb_sha256=comparisons,relative_to_disk5=full,adaptive_fraction=float(select.mean()),
                          inputs={k:sha(v) for k,v in data.items()},manifest=sha((out/'manifest.json').read_bytes())))
    save(out/'audit.json',summary)
    verified(out/'audit.json',sha(summary))
    print(summary.decode())


if __name__=='__main__':
    audit(*(Path(p).resolve() for p in sys.argv[1:]))
