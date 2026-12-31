import hashlib
import json
import numpy as np
from PIL import Image


def path_for(root,name):
    path, = [p for p in root.glob('*/'+name) if (p/'stats.json').is_file()]
    return path


def read(root,name,key):
    if name=='off':
        key=key.removesuffix('50')
    path=path_for(root,name)
    row=json.loads((path/'stats.json').read_text())['frames'][key]
    a=np.asarray(Image.open(path/(key+'.png')))
    assert a.shape==(1152,2048,3) and hashlib.sha256(a.tobytes()).hexdigest()==row['rgb']
    return a.astype('f')
