"""Capture the study's initial WebGL drawing buffer, with network disabled."""
import base64
import hashlib
from importlib.metadata import version
import io
import os
from pathlib import Path
import platform
import time


def sha(data):
    return hashlib.sha256(data).hexdigest()


def environment():
    from playwright.sync_api import sync_playwright
    if os.getenv("CHROMIUM"):
        binary = Path(os.environ["CHROMIUM"]).resolve()
    else:
        with sync_playwright() as pw:
            binary = Path(pw.chromium.executable_path).resolve()
            # Ensure the driver has processed its initialization before shutdown.
            pw.request.new_context().dispose()
    if not binary.is_file():
        raise ValueError("Install Playwright Chromium or set CHROMIUM to a Chromium executable")
    return {"chromium": sha(binary.read_bytes()), "system": platform.platform(),
            "capture": sha(Path(__file__).read_bytes()),
            **{p: version(p) for p in ("playwright", "numpy", "pillow")}}


def frame(html, runtime):
    from playwright.sync_api import sync_playwright, Error
    errors = []
    try:
        with sync_playwright() as pw:
            binary = Path(os.getenv("CHROMIUM") or pw.chromium.executable_path).resolve()
            if sha(binary.read_bytes()) != runtime["chromium"]:
                raise ValueError("Browser executable changed")
            browser = pw.chromium.launch(executable_path=str(binary), args=[
                "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                "--disable-dev-shm-usage", "--ignore-gpu-blocklist"])
            page = browser.new_page(offline=True, viewport={"width": 1672, "height": 941})
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.set_default_timeout(240000)
            start = time.perf_counter()
            page.set_content(html, wait_until="load")
            page.wait_for_function("window.completeStudy || window.failStudy")
            data = page.evaluate("""() => {
                const c = document.querySelector('#sand'), gl = c.getContext('webgl2');
                if (!window.completeStudy || window.failStudy || gl.isContextLost()) return null;
                gl.readPixels(1,1,1,1,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(4));
                if (gl.getError() !== gl.NO_ERROR) return null;
                return c.toDataURL("image/png").split(",")[1];
            }""")
            seconds = round(time.perf_counter()-start, 3)
            browser.close()
    except Error as exc:
        raise ValueError(f"Browser failed {str(exc)[:300]} {str(errors)[:500]}") from exc
    if errors or not data:
        raise ValueError(f"WebGL failure {str(errors)[:600]}")
    return base64.b64decode(data, validate=True), seconds


def metrics(png, baseline=None):
    from PIL import Image
    import numpy as np

    def pixels(raw):
        with Image.open(io.BytesIO(raw)) as image:
            if image.size != (2048, 1152) or image.format != "PNG":
                raise ValueError("Unexpected frame format or dimensions")
            rgb = np.asarray(image.convert("RGB"))
            if not np.any(rgb != rgb[0, 0]):
                raise ValueError("Uniform frame")
            return rgb

    current = pixels(png)
    luma = current.astype(np.float32) @ np.array([.2126, .7152, .0722], dtype=np.float32)
    hollow = luma[350:400, 515:770]
    rim = luma[245:285, 515:770]
    summary = {"hollow_mean": round(float(hollow.mean()), 3),
               "hollow_std": round(float(hollow.std()), 3),
               "rim_mean": round(float(rim.mean()), 3),
               "clipped_pct": round(float((current.max(axis=2) == 255).mean())*100, 4)}
    if baseline is not None:
        delta = np.abs(current.astype(np.int16)-pixels(baseline))
        summary.update(changed_pixels=int((delta.max(axis=2) > 0).sum()),
                       rgb_mae=round(float(delta.mean()), 5))
    return summary
