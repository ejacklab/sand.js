"""Render raw accessibility across individual barriers, without the broad grade."""
import ctypes as C
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image
from visibility import scene, evaluate, SIZE, STEP
from measure import LABEL,plate,write


def main(out):
    methods = ('original','probe','slopes','horizon','rays','lattice','fan')
    patches = {k:[] for k in (*methods,'reference')}
    LABEL['reference'] = '2048 rays'
    metrics = {}
    y,x = np.mgrid[-14:15,-14:15]+SIZE//2
    idx = np.ascontiguousarray((y*SIZE+x).ravel(),np.int32)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        so = folder/'rays.so'
        subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC','reference.cpp','-o',so],check=True)
        trace = C.CDLL(str(so)).visibility
        trace.restype = None
        for name,angle in [('slit',0),('slit',45),('wall',0),('ridge',45),('hollow',0)]:
            field = scene(name,angle)
            data = evaluate(folder,field,idx,methods)
            ref = np.empty(idx.size,np.float32)
            trace(C.c_void_p(field.ctypes.data),SIZE,SIZE,C.c_float(STEP),C.c_void_p(idx.ctypes.data),
                  len(idx),2048,C.c_float(24),C.c_void_p(ref.ctypes.data))
            data['reference'] = ref
            m = {}
            for k,values in data.items():
                raw = values.reshape(29,29)
                pixels = np.rint(255*raw).astype(np.uint8)
                patches[k].append(Image.fromarray(pixels).resize((145,145),Image.Resampling.NEAREST))
                m[k] = dict(center=raw[14,14],profile=raw[14].tolist(),mae=abs(values-ref).mean())
            metrics[name+str(angle)] = m
    write(out/'targets.json',metrics)
    plate(out/'targets.webp','Blocked sky    /    Which openings survive?',
          'Unlit maps    ·    white is clear sky    ·    each vertex occupies 5 × 5 pixels    ·    fixed 0–1 scale',
          ['Slit 0°','Slit 45°','Thin wall 0°','Ridge 45°','Hollow'],list(patches.items()))


if __name__=='__main__':
    main(Path(sys.argv[1]))
