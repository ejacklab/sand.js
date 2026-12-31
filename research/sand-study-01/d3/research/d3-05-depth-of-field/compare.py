"""Write an offline comparison page next to the full renders. No copied engine or frame data."""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import quote

from trials import lens_key


def relative(file, folder):
    if not file.is_file():
        raise ValueError(f"Missing comparison input {file}")
    return quote(os.path.relpath(file,folder),safe="/")


def write(work, refs):
    groups = json.loads((work/"results.json").read_text())["cases"]
    data = {}
    for case,values in groups.items():
        frames = {}
        for name,item in values["methods"].items():
            mode,taps = lens_key(name)
            radius = case.split("-")[1]
            frames[name] = dict(src=relative(work/name/(case+".png"),work),
                                live=relative(work/name/f"{mode}-{radius}-{taps}.html",work),
                                error=item["128"]["crop"],edge=item["128"]["boundary"],
                                detail=item["focus_gradient_ratio"])
        for suffix,tag in (("-128","reference-128"),("","reference-32")):
            frames[tag] = dict(src=relative(refs/(case+suffix)/"frame.png",work))
        data[case] = frames
    dest = work/"compare.html"
    text = PAGE.replace("__FRAMES__",json.dumps(data,separators=(",",":")).replace("<","\\u003c"))
    if dest.exists() and dest.read_text()!=text:
        raise ValueError("Existing comparison page differs. Select a fresh output folder.")
    dest.write_text(text)
    return dest


PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Study 01 · Depth of field</title>
<style>
* { box-sizing:border-box }
:root { color-scheme:dark; --sand:#ffc88e; --muted:#b3b6b6; --rule:#404347 }
body { margin:0; background:#141719; color:#f9f5ed; font:15px/1.45 system-ui,sans-serif }
main { max-width:1800px; padding:20px 3vw 18px; margin:auto }
header,nav,.controls,.result { display:flex; align-items:center; gap:14px; flex-wrap:wrap }
header { justify-content:space-between; margin-bottom:16px }
h1 { font-size:23px; line-height:1.2; font-weight:550; letter-spacing:-.5px; margin:4px 0 }
small,label { color:var(--muted); font-size:13px }
small { color:var(--sand); letter-spacing:.16em; font-weight:650 }
button,select { border:1px solid var(--rule); padding:8px 10px; background:#202427; color:inherit;
  font:inherit; border-radius:5px; cursor:pointer; max-width:100% }
label select { margin-left:5px; color:#fff }
button:hover,select:hover,button[aria-pressed=true] { border-color:var(--sand); color:var(--sand) }
.controls { justify-content:space-between; padding-bottom:12px; gap:7px }
.controls label { color:var(--sand); font-weight:600 }
.controls select { font-size:15px; font-weight:450 }
#swap { padding:6px 12px }
#pane { position:relative; overflow:auto; max-height:76vh; background:#090c0e }
#scene { width:min(100%,124vh); position:relative; aspect-ratio:16 / 9; margin:auto; --cut:50% }
#scene.native { width:2048px; height:1152px }
#scene img { position:absolute; inset:0; display:block; width:100%; height:100%; pointer-events:none }
#first { clip-path:inset(0 calc(100% - var(--cut)) 0 0) }
#handle { position:absolute; left:var(--cut); inset-block:0; width:2px; background:white;
  pointer-events:none; box-shadow:0 0 3px #1117 }
#handle::before { content:"↔"; position:absolute; left:1px; top:50%; transform:translate(-50%,-50%);
  padding-bottom:3px; display:grid; place-items:center; width:38px; height:35px; border-radius:50%;
  font-size:23px; line-height:1; background:white; color:#17191a; box-shadow:0 1px 8px #0003 }
#split { position:absolute; inset:0; width:100%; height:100%; margin:0; opacity:0; cursor:ew-resize }
#scene:focus-within { outline:2px solid var(--sand); outline-offset:-2px }
.caption { position:absolute; top:14px; padding:5px 10px; border-radius:4px; background:#141719e0;
  color:white; pointer-events:none; font-size:13px }
#leftMark { left:14px }
#rightMark { right:14px }
.result { justify-content:space-between; margin:12px 0 10px; font-variant-numeric:tabular-nums }
.result span { color:var(--sand); font-weight:600 }
footer { border-top:1px solid var(--rule); padding-top:11px; color:var(--muted); font-size:13px }
a { color:var(--sand); text-underline-offset:3px }
@media(max-width:720px) {
 main { padding:14px }
 .controls label { flex-basis:100% }
 nav { gap:8px }
 #swap { order:3 }
 .caption { font-size:11px; top:5px; padding:4px 6px }
 #leftMark { left:5px }
 #rightMark { right:5px }
}
</style>
<main>
<header>
  <div><small>SAND.JS &nbsp; / &nbsp; STUDY 01 &nbsp; / &nbsp; D3–05</small><h1>Depth of field</h1></div>
  <nav>
    <label>Focus<select id="row"><option value="180">Far · 0.180</option><option value="352" selected>Middle · 0.352</option><option value="750">Near · 0.750</option></select></label>
    <label>Pupil radius<select id="radius"><option value="12">12 · Narrow</option><option value="32" selected>32 · Wide</option></select></label>
    <button id="zoom" aria-pressed="false">Native size</button>
  </nav>
</header>
<div class="controls">
  <label>Left<select id="left"></select></label>
  <button id="swap" aria-label="Swap left and right images">⇄ &nbsp; Swap</button>
  <label>Right<select id="right"></select></label>
</div>
<div id="pane">
  <div id="scene">
    <img id="second" alt="Right render"><img id="first" alt="Left render">
    <div id="handle"></div>
    <div class="caption" id="leftMark"></div><div class="caption" id="rightMark"></div>
    <input id="split" type="range" min="0" max="1000" value="500" aria-label="Image divider">
  </div>
</div>
<div class="result" aria-live="polite"><div id="leftData"></div><div id="rightData"></div></div>
<footer>Drag the divider or use the arrow keys. Native size shows one source pixel per CSS pixel.
Errors compare the interior and boundary against 128 pupil views. Detail is focused contrast relative to pinhole.
At radius 12, legacy blur slopes use 37.5% strength. Tap counts exclude depth probes.
The interactive previews start at the middle row.</footer>
</main>
<script>
const data = __FRAMES__;
const get = id => document.getElementById(id);
const names = {off:'Pinhole',original:'Original 52',prototype:'Prototype 52',
    'reference-128':'Aperture · 128 views','reference-32':'Aperture · 32 views',
    'combined_filter-52':'Combined + filter 52','bounded_filter-52':'Bounded + filter 52'};
function label(name) {
    if (names[name]) return names[name];
    const [method, count='32'] = name.split('-');
    return method[0].toUpperCase()+method.slice(1)+' '+count;
}
const order = [...new Set(['off','original','prototype','combined-52','combined-64',
    'combined_filter-52','reference-128','reference-32',...Object.keys(data['352-32'])])];
for (const side of ['left','right']) {
    for (const key of order) get(side).add(new Option(label(key),key));
}
get('left').value='original';
get('right').value='combined-64';
function refresh() {
    const views = data[get('row').value+'-'+get('radius').value];
    for (const [side,id] of [['left','first'],['right','second']]) {
        const key = get(side).value;
        const view = views[key];
        get(id).src=view.src;
        get(id).alt=label(key);
        get(side+'Mark').textContent=label(key);
        const info = get(side+'Data');
        info.textContent='';
        const cap = document.createElement('span');
        cap.textContent=side==='left'?'L  ':'R  ';
        info.append(cap);
        if (view.live) {
            const link=document.createElement('a');
            link.href=view.live;
            link.textContent='Refocus';
            link.target='_blank';
            link.rel='noopener';
            info.append('Interior '+view.error.toFixed(2)+' · Edge '+view.edge.toFixed(2)+
                ' · Detail '+(100*view.detail).toFixed(1)+'%  ·  ',link);
        } else info.append(label(key));
    }
}
for (const id of ['row','radius','left','right']) get(id).onchange=refresh;
get('split').oninput=() => get('scene').style.setProperty('--cut',get('split').value/10+'%');
get('swap').onclick=() => {
    const a=get('left').value;
    get('left').value=get('right').value;
    get('right').value=a;
    refresh();
};
get('zoom').onclick=() => {
    const on=get('scene').classList.toggle('native');
    get('zoom').setAttribute('aria-pressed',String(on));
    get('zoom').textContent=on?'Fit image':'Native size';
    const pane=get('pane');
    pane.scrollLeft=(pane.scrollWidth-pane.clientWidth)/2;
    pane.scrollTop=(pane.scrollHeight-pane.clientHeight)/2;
};
refresh();
</script>
</html>
"""


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("--refs",type=Path)
    args = cli.parse_args()
    print(write(args.work,args.refs or args.work/"pupil"))
