"""One isolated Playwright run, with no edits to the baseline HTML."""
import argparse
import base64
import hashlib
import json
import os
import platform
import statistics
import threading
import time
from importlib.metadata import version
from pathlib import Path

import psutil
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "Sand-Study-01.html"
EXPECTED = "39eaf890831e67228afc02af5fe251329fe314fce642a0fa56da9657f4a1839a"
FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         "--in-process-gpu", "--ignore-gpu-blocklist"]

def digest(data):
    return hashlib.sha256(data).hexdigest()

def baseline():
    data = BASE.read_bytes().replace(b"\r\n", b"\n")
    if digest(data) != EXPECTED:
        raise ValueError("Study HTML changed. Restore the pinned baseline before comparing.")
    return data.decode()

class Meter:
    """Sum browser subtree CPU seconds. Sample resident bytes including shared pages."""
    def __init__(self, root):
        self.root = root
        self.done = threading.Event()
        self.series = []
        self.cpu = {}

    def sample(self):
        rss = 0
        for p in [self.root] + self.root.children(recursive=True):
            try:
                t = p.cpu_times()
                rss += p.memory_info().rss
                self.cpu[p.pid] = t.user + t.system
            except psutil.NoSuchProcess:
                continue
        self.series.append(rss)

    def watch(self):
        while not self.done.wait(.10):
            self.sample()

    def measure(self, action):
        self.sample()
        initial = sum(self.cpu.values())
        worker = threading.Thread(target=self.watch, daemon=True)
        worker.start()
        t0 = time.perf_counter()
        try:
            action()
        finally:
            dt = time.perf_counter() - t0
            self.done.set()
            worker.join()
        self.sample()
        return dict(wall_ms=round(dt*1000, 2), cpu_ms=round(1000*(sum(self.cpu.values())-initial), 2),
                    peak_tree_rss_mib=round(max(self.series)/2**20, 2),
                    start_tree_rss_mib=round(self.series[0]/2**20, 2), rss_samples=len(self.series))

SYNC = """y => {
 const c = document.getElementById('sand');
 if(y !== null){
  const r=c.getBoundingClientRect();
  c.dispatchEvent(new PointerEvent('pointerdown',{clientY:r.top+y*r.height}));
 }
 const gl=c.getContext('webgl2');
 gl.readPixels(c.width>>1,c.height>>1,1,1,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(4));
 if (gl.isContextLost() || gl.getError()!==gl.NO_ERROR) throw Error('Invalid GL result');
}"""

def capture(page, path):
    uri=page.evaluate("document.getElementById('sand').toDataURL()")
    data=base64.b64decode(uri.split(',')[1])
    path.write_bytes(data)
    return digest(data)

def run(html, out, positions, executable=None):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    report = dict(html_sha256=digest(html.encode()), platform=platform.system(), arch=platform.machine(),
                  python=platform.python_version(), playwright=version('playwright'), flags=FLAGS,
                  positions=positions, output={}, console=[], errors=[])
    with sync_playwright() as pw:
        before={p.pid for p in psutil.Process().children(recursive=True)}
        browser=pw.chromium.launch(executable_path=executable, headless=True, args=FLAGS)
        report['browser']=browser.version
        children=psutil.Process().children(recursive=True)
        roots=[p for p in children if p.pid not in before and p.ppid() in before]
        if len(roots)!=1:
            raise RuntimeError("Cannot identify a single Chromium process tree")
        page=browser.new_page(viewport={'width':1672,'height':941})
        page.set_default_timeout(180000)
        page.on("pageerror",lambda e:report["errors"].append(str(e)))
        page.on("console",lambda msg:report["errors" if msg.type=='error' else 'console'].append(msg.text))
        def first():
            page.set_content(html, wait_until='load')
            page.wait_for_function("window.completeStudy || window.failStudy", polling=25)
            if page.evaluate("!!window.failStudy"):
                raise RuntimeError(report['errors'])
            page.evaluate(SYNC,None)
        report['initial']=Meter(roots[0]).measure(first)
        print('initial',report['initial'],report['console'],flush=True)
        report["device"]=page.evaluate("""() => {
          const c=document.getElementById('sand'),g=c.getContext('webgl2');
          const ext=g.getExtension('WEBGL_debug_renderer_info');
          return {renderer:ext?g.getParameter(ext.UNMASKED_RENDERER_WEBGL):g.getParameter(g.RENDERER),
                  width:c.width,height:c.height,revision:THREE.REVISION,
                  gpu_timer_available:!!g.getExtension('EXT_disjoint_timer_query_webgl2')};
        }""")
        report['output']['initial']=capture(page,out/'initial.png')
        report['focus']=[]
        for i,y in enumerate(positions):
            report['focus'].append(Meter(roots[0]).measure(lambda:page.evaluate(SYNC,y)))
            report['output'][f'focus{i}']=capture(page,out/f'focus{i}.png')
        browser.close()
    if report['errors'] or len(set(report['output'].values()))<2:
        raise RuntimeError(str(report['errors']) or 'No focus change detected')
    for k in ('wall_ms','cpu_ms','peak_tree_rss_mib'):
        report.setdefault('focus_median',{})[k]=statistics.median(f[k] for f in report['focus'])
    (out/'run.json').write_text(json.dumps(report,indent=2)+'\n')
    print('focus median',report['focus_median'],flush=True)
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out')
    args=ap.parse_args()
    run(baseline(),args.out,[.79,.19,.58],os.getenv("CHROMIUM"))
