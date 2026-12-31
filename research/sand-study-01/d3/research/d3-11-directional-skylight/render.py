from io import BytesIO
from pathlib import Path
import re
import time
import numpy as np
from PIL import Image
from sky import D3
import replay
from checks import save, verified
from capture import sha

engine = None


def compile_pair(r, js):
    v, f = re.findall(r'(?:vertex|fragment)Shader:\s*`([^`]+)`',js)[:2]
    return replay.program(r.gl,v,f)


def check(obs):
    global engine
    folder = Path(obs['folder'])
    js = verified(folder/obs['script'],obs['sha']).decode()
    if engine is None:
        engine = replay.Replay()
    r = engine
    pid = compile_pair(r,js)
    start = time.perf_counter()
    raw, rgb = r.capture(pid)
    elapsed = time.perf_counter()-start
    r.gl.glDeleteProgram(pid)
    files = {}
    for key, pixels in [('raw',raw),('focus',rgb)]:
        stream = BytesIO()
        Image.fromarray(pixels).save(stream,'PNG',compress_level=2)
        path = folder/(obs['name']+'-'+key+'.png')
        save(path,stream.getvalue())
        files[path.name] = sha(stream.getvalue())
    if obs['name']=='original':
        ref = np.array(Image.open(D3.parent/'Sand-Study-01.png').convert('RGB'))
        if not np.array_equal(ref,rgb):
            raise ValueError('Published baseline mismatch')
    return dict(files=files,driver=r.driver,scene=r.scene_sha,seconds=elapsed,
                rgb=sha(rgb.tobytes()),alpha=sha(raw[:,:,3].tobytes()))
