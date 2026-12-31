"""One SRR checker. Keep large readbacks in the ignored state directory."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def digest(path):
    with path.open('rb') as f:
        h=sha256()
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
        return h.hexdigest()


def check(obs):
    dest=Path(obs['dest'])
    dest.mkdir(exist_ok=True,parents=True)
    subprocess.run([sys.executable,'-B',HERE/obs['driver'],dest,*obs['args']],check=True)
    return {key:digest(dest/key) for key in obs['outputs']}
