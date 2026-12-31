"""The SRR boundary. Check one frozen build, optionally capture it and report its pixels."""
from pathlib import Path
import subprocess
from capture import sha


def verified(path, digest):
    data = path.read_bytes()
    if sha(data) != digest:
        raise ValueError(f"Artifact mismatch {path}")
    return data


def save(path, data):
    if path.exists():
        verified(path, sha(data))
    else:
        with path.open("xb") as stream:
            stream.write(data)


def check(obs):
    folder = Path(obs["out"])
    script = verified(folder / obs["js"], obs["js_sha"])
    html = verified(folder / obs["html"], obs["html_sha"])
    if html.count(script) != 1:
        raise ValueError("HTML does not embed the exact candidate once")
    syntax = subprocess.run(["node", "--check"], input=script, capture_output=True)
    if syntax.returncode:
        raise ValueError(syntax.stderr.decode(errors="replace")[:400])
    result = {"syntax": "ok", "html": obs["html"]}
    if "runtime" in obs:
        from capture import frame, metrics
        reference = obs.get("reference")
        baseline = verified(folder / reference["file"], reference["sha"]) if reference else None
        png, elapsed = frame(html.decode(), obs["runtime"])
        digest = sha(png)
        name = f'{obs["id"]}-{digest[:16]}.png'
        result.update(metrics(png, baseline), png=name, png_sha=digest, capture_s=elapsed)
        save(folder / name, png)
    return result
