"""Produce exactly one capture, or take interleaved measurements of a frozen set."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from setup04 import HERE
from experiment import study
from checks import save
from io import BytesIO
from modules import d3_01_volumetric, d3_05_dof
import replay as es
from terrain import Dunes, FRAG, VERT
from variants import apply


def source(scene, name, control):
    if scene == "dunes":
        if control != "normal":
            raise ValueError("Interactions are Study 01 diagnostics only")
        return apply(FRAG, scene, name)
    script, _ = study()
    if control == "dust":
        script = d3_01_volumetric.apply(script, .25)
    elif control == "lens":
        script = d3_05_dof.apply(script, .5)
    elif control != "normal":
        raise ValueError(control)
    return apply(script, scene, name)


def prepare(scene, folder):
    return es.Replay() if scene == "study" else Dunes((folder/"bed.bin").read_bytes())


def png_bytes(rgb):
    output = BytesIO()
    Image.fromarray(rgb).save(output, format="PNG")
    return output.getvalue()


def capture(scene, folder, name, control):
    renderer = prepare(scene, folder)
    gl = renderer.gl
    script = source(scene, name, control)
    if scene == "study":
        if control == "dust":
            # WebGLProgram provides this built-in to both stages. The reused
            # standalone compiler only declares it in the vertex header.
            fragment = renderer.draws[0]["fragment"]
            start = renderer.source.index(fragment)
            script = script[:start]+"uniform vec3 cameraPosition;\n"+script[start:]
        if control == "lens":
            # D3-02's compile guard only accepts differences in the first fragment.
            lens = renderer.draws[1]
            lens_code = script.rsplit("fragmentShader:"+chr(96), 1)[1].split(chr(96), 1)[0]
            renderer.focus = es.program(gl, lens["vertex"], lens_code)
            script = script.replace(lens_code, lens["fragment"])
        raw, rgb = renderer.capture(renderer.compile(script))
        # Save the original encoded, pre-lens target for the interaction measurement.
        if name in ("clear", "probe50") and control == "normal":
            save(folder/(name+"-raw.png"), png_bytes(raw))
    else:
        rgb = renderer.capture(script)[:, :, :3]
        if name == "clear":
            raw = renderer.capture(script, True)
            if not np.isfinite(raw).all() or raw.min() <= 0:
                raise ValueError("Missing visible geometry or invalid float readback")
            out = BytesIO()
            np.save(out, raw[:, :, 3])
            save(folder/"distance.npy", out.getvalue())
    return rgb, renderer


if __name__ == "__main__":
    scene, root, name, control, png = sys.argv[1:]
    image, renderer = capture(scene, Path(root), name, control)
    save(Path(root)/png, png_bytes(image))
    print(json.dumps(dict(scene_sha=renderer.scene_sha, driver=renderer.driver)))
