"""Check that the visible browser canvas matches the native replay."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from measure import load,write
import build
from capture import sha


def compare(root,folder,out):
    frames = load(root/'all.json')
    public = np.array(Image.open(build.D3.parent/'Sand-Study-01.png').convert('RGB'))
    report = {}
    for n in ('original','probe','lattice','graded'):
        browser = np.array(Image.open(folder/(n+'.png')).convert('RGB'))[:1152]
        page = root/frames[n]
        native = np.array(Image.open(page/'focus.png'))
        diff = abs(browser.astype(np.int16)-native)
        if browser.shape!=(1152,2048,3) or diff.mean()>1 or np.quantile(diff,.95)>2:
            raise ValueError('Check viewport and graphics context')
        report[n] = dict(browser=sha(browser.tobytes()),page=sha((page/'preview.html').read_bytes()),
                         mean=diff.mean(),p95=np.quantile(diff,.95),max=int(diff.max()),
                         public_changed=int(np.any(browser!=public,axis=2).sum()))
    write(out/'browser.json',report)


if __name__=='__main__':
    compare(*map(Path,sys.argv[1:]))
