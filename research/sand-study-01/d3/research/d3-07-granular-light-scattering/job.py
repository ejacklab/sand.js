from pathlib import Path
import json
import subprocess
import sys
from render import HERE
from capture import sha


def check(obs):
    path = Path(obs['path'])
    path.mkdir(exist_ok=True,parents=True)
    subprocess.run([sys.executable,'-B',HERE/'render.py',path,obs['name']],check=True)
    frames = json.loads((path/'stats.json').read_text())['frames']
    return {name:sha((path/name).read_bytes()) for name in
            ['stats.json']+[key+'.png' for key in frames]}
