"""Fast regression tests. Run directly in the study environment."""
import json
import runpy
import subprocess
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from render import HERE, kernel, source_for, shader, experiment
from cap import cap
import job
import reference
from render import d3_07_granular_scattering as probe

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

    def test_wall_requires_visibility(self):
        # Mutate only the in-memory copy. Keep facing and energy checks intact.
        code = kernel()
        for anchor in ('if(2*top[', 'if(3*top[', 'if(y>=top['):
            self.assertEqual(code.count(anchor), 1)
            code = code.replace(anchor, '// '+anchor)
        def measure(source):
            js = source + (HERE/'bench.js').read_text()
            return json.loads(subprocess.check_output(['node','-'], input=js.encode()))


        def cases(rows, scene):
            return {(r['mode'], r['material'], r['direction']): r for r in rows
                    if r['scene']==scene and r['mode']!='inside' and r['warm']==128}

        rows, bypass = measure(kernel()), measure(code)
        lit, wall, leaks = cases(rows, 'open'), cases(rows, 'wall'), cases(bypass, 'wall')
        self.assertEqual(len(lit), 24)
        for key, donor in lit.items():
            with self.subTest(case=key):
                self.assertEqual(donor['input'], wall[key]['input'])
                self.assertGreater(min(donor['received']), 0)
                self.assertLessEqual(max(wall[key]['received']), 1e-6)
                self.assertGreater(max(leaks[key]['received']), 1e-6)

    def test_reference_visibility(self):
        top, tint, owner = reference.scene(True)
        args = (top, *reference.material(top, tint)[:4])
        def received():
            _, total, _ = reference.radiosity(*args)
            return (total[owner==2] @ reference.Y).mean()
        self.assertLessEqual(received(), 1e-6)
        with patch.object(reference, 'visible', lambda top,i,j: np.ones(len(i))):
            self.assertGreater(received(), 1e-6)

    def test_probe_cache(self):
        # Exercise SRR and job.check with a tiny artifact instead of a GLES draw.
        def capture(command, check):
            path = Path(command[-2])
            source = source_for('')
            if command[-1] == 'probe':
                source = probe.apply(source, 1)
            (path/'stats.json').write_text(json.dumps({'frames': {}, 'js': sha256(source.encode()).hexdigest()}))

        original = probe.apply
        def changed(source, amount):
            return original(source, amount).replace('nearbySun-sunVis', 'nearbySun-0.9*sunVis')

        def wave():
            records = runpy.run_path(str(HERE/'run.py'))['records']
            for name, script in [('off', source_for('')), ('probe', probe.apply(source_for(''), 1))]:
                inputs = json.loads(records[name].path.read_text())['inputs']
                self.assertEqual(inputs['observations']['js'], sha256(script.encode()).hexdigest())
            return records['off'].reused, records['probe'].reused

        with TemporaryDirectory() as folder, patch.object(job.subprocess, 'run', side_effect=capture) as draw:
            with patch.object(sys, 'argv', ['run.py', folder, 'cache', 'off', 'probe']):
                self.assertEqual(wave(), (False, False))
                self.assertEqual(wave(), (True, True))
                with patch.object(probe, 'apply', changed):
                    self.assertEqual(wave(), (True, False))
                    self.assertEqual(wave(), (True, True))
            self.assertEqual(draw.call_count, 3)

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
