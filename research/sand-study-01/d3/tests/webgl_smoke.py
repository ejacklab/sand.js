"""Explicit QA only. Compile all probes at reduced size. Never use these frames to rank them."""
import importlib
import json
import os
from playwright.sync_api import sync_playwright

from catalog import CATALOG
from experiment import study
from modules.common import replace_once


def smoke():
    base, template = study()
    results = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--disable-dev-shm-usage", "--ignore-gpu-blocklist"])
        for name in ["baseline", *CATALOG]:
            script = base if name == "baseline" else importlib.import_module(
                "modules." + CATALOG[name][0]).apply(base, .5)
            script = replace_once(script, "W=2304, H=2560, step=1.13", "W=768, H=896, step=3.39")
            script = replace_once(script, "w=2048", "w=640")
            errors = []
            page = browser.new_page(offline=True, viewport={"width": 640, "height": 360})
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.set_content(template.replace(base, script, 1))
            page.wait_for_function("window.completeStudy || window.failStudy", timeout=90000)
            if errors or not page.evaluate("window.completeStudy"):
                raise ValueError(f"{name} failed to draw {errors}")
            def read():
                return page.evaluate("document.querySelector('#sand').toDataURL()")
            initial = read()
            if name == "baseline":
                baseline = initial
            elif initial == baseline:
                raise ValueError(f"{name} no visible effect")
            page.keyboard.press("ArrowDown")
            moved = read() != initial
            page.keyboard.press("r")
            reset = read() == initial
            if not (moved and reset) or errors:
                raise ValueError(f"{name} focus failed {errors}")
            results[name] = {"differs_from_baseline": initial != baseline, "refocus": moved,
                             "exact_reset": reset, "errors": errors}
            page.close()
        browser.close()
    return results


if __name__ == "__main__":
    print(json.dumps(smoke(), indent=2))
