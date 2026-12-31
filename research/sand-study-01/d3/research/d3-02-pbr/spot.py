"""Post-hoc diagnostic around (1557,384). Only the debug output is changed."""
import json
import sys
from pathlib import Path

import numpy as np

from checks import save
from models import apply
from modules.common import replace_once
from replay import Replay

OUTPUT = "gl_FragColor=vec4(sqrt(rgb*.45),clamp((toEye.z-3500.)/3200.,0.,1.));"


def probe():
    r = Replay()
    x, y = 1557, 384
    tx, ty = [int((a+.5)*t/s) for a, t, s in zip([x, y], *r.sizes)]
    patch = np.s_[ty-2:ty+3, tx-2:tx+3, :]

    def read(name, output):
        code = replace_once(apply(r.source, name), OUTPUT, "gl_FragColor=vec4("+output+");")
        r.draw(r.compile(code))
        return r.pixels(0)[patch].astype(float)/255

    material = read("beck15", "mat.r, light, nv, mat.a")
    # Scale dot loss by 100 to resolve the narrow peak and glint by 1/8.
    expression = "100.*(1.-dot(N,H)), dot(V,H), glint/8., 1."
    new = read("beck15", expression)
    old = read("baseline", expression)
    j, i = np.unravel_index(new[:, :, 2].argmax(), new.shape[:2])
    tone, nl, nv, weight = material[j, i]
    loss, vh, value, _ = new[j, i]
    if value >= 1 or loss >= 1:
        raise ValueError("Debug scale insufficient")
    return dict(output_xy=[x, y], nearest_xy=[tx, ty], peak_xy=[tx+int(i)-2, ty+int(j)-2],
                tone=tone, nl=nl, nv=nv, nh=1-loss/100, vh=vh, sunVis=weight/.38,
                original=old[j, i, 2]*8, beck15=value*8,
                original_patch=(old[:, :, 2]*8).round(4).tolist(),
                beck15_patch=(new[:, :, 2]*8).round(4).tolist())


if __name__ == "__main__":
    save(Path(sys.argv[1]), (json.dumps(probe(), indent=2)+"\n").encode())
