"""Instrument copies of interactive pages and validate native WebGL 2 readbacks."""
import argparse
import base64
from io import BytesIO
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image

from score import compare, read
from trials import digest, lens_key

CASES = ("off","original","prototype","disc","bilateral","layers","disc-52","disc-64","closest-64","mixed-64",
         "silhouette-52","masked-52", "masked-64", "filtered-52",
        "bounded-52", "bounded-64", "bounded_filter-52",
        "combined-52", "combined-64", "combined_filter-52")

# Keep the study's own initial animation frame and event handlers.
PROBE = """
<script>
requestAnimationFrame(() => {
    const c = document.querySelector('#sand');
    const gl = c.getContext('webgl2');
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    const result = {browser: navigator.userAgent,
        gpu: ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
        complete: !!window.completeStudy && !window.failStudy, sizes: [c.width,c.height],
        cache: window.measuredTarget || null, events: {}};
    // Regular grid of actual framebuffer samples. No CSS scaling or interpolation.
    const sample = document.createElement('canvas');
    sample.width = 341;
    sample.height = 192;
    const ctx = sample.getContext('2d');
    const tiny = ctx.createImageData(341,192);
    function capture() {
        const p = new Uint8Array(c.width*c.height*4);
        gl.readPixels(0,0,c.width,c.height,gl.RGBA,gl.UNSIGNED_BYTE,p);
        return new Uint32Array(p.buffer);
    }
    const start = capture();
    const data = new Uint32Array(tiny.data.buffer);
    for (let y=0;y<192;y++) for (let x=0;x<341;x++) {
        data[y*341+x] = start[(1151-6*y-3)*2048+x*6+3];
    }
    ctx.putImageData(tiny,0,0);
    result.data = sample.toDataURL('image/png').split(',')[1];
    let previous = start;
    function check(key, action) {
        action();
        const p = capture();
        let changed = 0;
        let fromStart = 0;
        for (let i=0;i<p.length;i++) {
            if (p[i] !== previous[i]) changed++;
            if (p[i] !== start[i]) fromStart++;
        }
        result.events[key] = [changed,fromStart];
        previous = p;
    }
    const key = k => () => window.dispatchEvent(new KeyboardEvent('keydown',{key:k}));
    const rect = c.getBoundingClientRect();
    const tap = x => () => c.dispatchEvent(new PointerEvent('pointerdown',{
        clientX: rect.left+rect.width*x, clientY: rect.top+rect.height*.40}));
    check('tap',tap(.25));
    check('sameRow',tap(.30));
    check('up',key('ArrowUp'));
    check('down',key('ArrowDown'));
    check('r',key('R'));
    check('again',tap(.25));
    check('double',() => c.dispatchEvent(new MouseEvent('dblclick')));
    result.error = gl.getError();
    result.lost = gl.isContextLost();
    document.documentElement.textContent = 'DOF_BEGIN'+JSON.stringify(result)+'DOF_END';
});
</script>
"""


def page(work, name):
    mode, taps = lens_key(name)
    return work/name/f"{mode}-32-{taps}.html"


def instrument(work,name):
    s = page(work,name).read_text()
    if s.count("</html>")!=1:
        raise ValueError("Unexpected page")
    if "uniforms.linearCache=" in s:
        s = s.replace("  view.add(unpack);","""  window.measuredTarget = [
    decoded.texture.type, decoded.texture.minFilter, decoded.texture.generateMipmaps,
    decoded.width, decoded.height
  ];
  view.add(unpack);""")
    return s.replace("</html>",PROBE+"</html>")


def prepare(work, folder):
    folder.mkdir(parents=True,exist_ok=True)
    for name in CASES:
        (folder/(name+".html")).write_text(instrument(work,name))


def validate(work,folder,name):
    if (folder/(name+".html")).read_text()!=instrument(work,name):
        raise ValueError("Stale browser test "+name)
    raw = (folder/(name+".dom")).read_text()
    m = re.search(r"DOF_BEGIN(\{.*\})DOF_END",raw)
    if not m:
        raise ValueError("No WebGL result for "+name)
    result = json.loads(m[1])
    if (not result["complete"] or result["error"] or result["lost"] or
            result["sizes"]!=[2048,1152]):
        raise ValueError("WebGL failure "+name)
    want = [1016,1008,True,3031,1704] if name in ("closest-64","mixed-64","filtered-52","bounded_filter-52","combined_filter-52") else None
    if result["cache"]!=want:
        raise ValueError("Unexpected auxiliary target "+name)
    data = base64.b64decode(result.pop("data"),validate=True)
    pixels = np.asarray(Image.open(BytesIO(data)).convert("RGB"))
    if pixels.shape!=(192,341,3) or pixels.std()<1:
        raise ValueError("Unexpected blank render "+name)
    events = result["events"]
    if list(events)!=["tap","sameRow","up","down","r","again","double"] or events["again"]!=events["tap"]:
        raise ValueError("Incomplete browser event sequence "+name)
    for event,(delta,initial) in events.items():
        expected = name!="off" and not (event=="sameRow" and name in ("original","prototype"))
        if bool(delta)!=expected or bool(initial)!=(name!="off" and event not in ("r","double")):
            raise ValueError(f"Unexpected change {name} {event} {delta} {initial}")
    result["native_difference"] = compare(pixels,read(work/name/"352-32.png")[3::6,3::6])
    result["html"] = digest(page(work,name))
    png = folder/(name+".png")
    png.write_bytes(data)
    result["png"] = digest(png)
    return result


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("prepare","verify"))
    cli.add_argument("work",type=Path)
    cli.add_argument("folder",type=Path)
    cli.add_argument("cases",nargs="*")
    args = cli.parse_args()
    if args.action=="prepare":
        prepare(args.work,args.folder)
    else:
        details = {name:validate(args.work,args.folder,name) for name in args.cases or CASES}
        print(json.dumps(details,indent=2))
