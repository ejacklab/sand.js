"""Report V8 inlining decisions for the pinned Study 01 grid. Run separately from timings."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
STUDY = ROOT.parent / "study.js"
EXPECTED = "dc012aba3c399202cea1c1706d35805b472e32c019d2d6375c5d6524ef7972b4"


def run_grid():
    from playwright.sync_api import sync_playwright

    source = STUDY.read_text(encoding="utf-8")
    if hashlib.sha256(source.encode()).hexdigest() != EXPECTED:
        raise ValueError("Expected the Study 01 source pinned in README.md")
    setup = source[source.index("const W="):source.index("function makeSurface()")]
    loop = source[source.index("  for(let j=0; j<=Math.ceil(H/3);j++){"):
                  source.index("  for(let y=0;y<H;y++){")]
    code = ("'use strict';\n" + setup
            + "const stride=W/3+1,base=new Float32Array(stride*(Math.ceil(H/3)+1));\n"
            + "function run(){\n" + loop + "}\nreturn {run,base};")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=os.getenv("CHROMIUM"),
                                     args=["--js-flags=--trace-turbo-inlining"])
        page = browser.new_page()
        page.evaluate("code => { globalThis.study = new Function(code)(); }", code)
        page.evaluate("""() => {
          for(let i=0;i<4;i++) study.run();
          if(study.base.length!==657495 || !study.base.every(Number.isFinite))
            throw Error("Invalid grid");
        }""")
        print("Chromium " + browser.version)
        browser.close()


def report():
    # Playwright's browser log includes V8 stdout. Keep only distinct decisions.
    result = subprocess.run([sys.executable, __file__, "--grid"],
                            env={**os.environ, "DEBUG": "pw:browser"},
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise SystemExit(result.stdout[-2000:])
    matches = set()
    for line in result.stdout.splitlines():
        if line.startswith("Chromium "):
            print(line)
        if "Inlining " in line and re.search(r"SharedFunctionInfo (run|land|hollow|noise|square|clamp)>", line):
            matches.add(re.sub(r"0x[0-9a-fA-F]+", "address", line[line.index("Inlining "):]))
    if not matches:
        raise SystemExit("No matching decisions captured. Check browser tracing support and log format.")
    print("\n".join(sorted(matches)))


if __name__ == "__main__":
    if sys.argv[1:] == ["--grid"]:
        run_grid()
    else:
        report()
