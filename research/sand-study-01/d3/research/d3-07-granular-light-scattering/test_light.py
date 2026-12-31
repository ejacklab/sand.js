"""Fast regression tests. Run directly in the study environment."""
import json
import subprocess
import unittest
from hashlib import sha256
import numpy as np

from render import HERE, kernel, source_for, shader, experiment
from cap import cap

def load(name):
    return json.loads((HERE/'evidence'/(name+'.json')).read_text())


class Transport(unittest.TestCase):
    def test_baseline(self):
        source=experiment.study()[0]
        self.assertEqual(source_for(''),source)
        sha=sha256((HERE.parents[2]/'Sand-Study-01.png').read_bytes()).hexdigest()
        self.assertEqual(load('browser')['baseline']['png_sha'],sha)
        for e in ('geometry','pbr','sky','ao','glints'):
            self.assertNotEqual(source_for(e),source)
        with self.assertRaises(ValueError):
            shader('','')

    def test_bench(self):
        js=kernel()+(HERE/'bench.js').read_text()
        rows=json.loads(subprocess.check_output(['node','-'],input=js.encode()))
        self.assertEqual(rows,load('bench'))
        self.assertEqual(len(rows),139)
        for row in rows:
            self.assertTrue(all(0<=x<=1.000001 for x in row['total']))
            if row['scene']=='wall' or (row['mode']=='dense' and row['scene']=='saddle'):
                self.assertEqual(max(row['received']),0)
            if row['scene']=='saddle' and row['mode']=='bounce':
                self.assertGreater(row['received'][0],0)
            if row['scene']=='cap' and row['mode']=='inside':
                d=np.hypot(1,row['rise'])
                coeff=np.array(dict(dry=[.20,.34,.54],wet=[.16,.28,.46],
                                    quartz=[.06,.07,.09],dark=[.90,1.10,1.30])[row['material']])
                survival=np.array(row['received'])/row['input']/row['debit']
                np.testing.assert_allclose(survival,np.exp(-d*coeff),rtol=1e-6)

    def test_cap(self):
        for m in ['dry','wet','dark','quartz']:
            a=cap(5,3,1,m)[1]
            b=cap(5,3,-1,m)[1]
            np.testing.assert_allclose(a,b[:,::-1],atol=1e-7)

    def test_reference(self):
        data=load('reference')
        for k in ('raw_mae','matched_mae'):
            a=data['open']['methods']
            self.assertLess(np.mean(a['dense'][k]),np.mean(a['bounce'][k]))
        b=data['blocked']['methods']
        self.assertGreater(b['probe']['mean_Y'],0)
        self.assertEqual(b['dense']['mean_Y'],0)

    def test_evidence(self):
        frames=load('frames')['runs']
        scale=load('scale')
        self.assertEqual(len(load('pairs')),5)
        self.assertEqual(sum(len(v['frames']) for v in frames.values()),44)
        for group in scale.values():
            for key in ('top','tint'):
                self.assertEqual(len({r[key] for r in group.values()}),1)
        for name,row in scale['1'].items():
            for k in ('top','tint','map'):
                self.assertEqual(row[k],frames[name]['bake'][k])
            self.assertEqual(frames[name]['scene'],frames['off']['scene'])
            for tag,info in frames[name]['frames'].items():
                off=frames['off']['frames'][tag.removesuffix('50')]
                self.assertGreater(info['rms'],.9*off['rms'])
                self.assertLess(abs(info['shift']),5)
                self.assertEqual(info['clip_pct'],0)


if __name__=='__main__':
    unittest.main()
