"""Small numerical and checkpoint tests. No new terrain draw required."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from srr import run_group
import job
from storage import HERE, experiment, source, shaders, d3_10_hdr
from capture import sha
from browser import script
from operators import tone
from hdr import observation
from measure_hdr import CURVES
import fixtures


def read(name):
    return json.loads((HERE/'evidence'/(name+'.json')).read_text())


class Controls(unittest.TestCase):
    def test_frozen(self):
        js,_=experiment.study()
        self.assertEqual(source('plain'),js)
        self.assertEqual(read('browser')['baseline']['png_sha'],
                         job.digest(HERE.parents[2]/'Sand-Study-01.png'))
        for name in CURVES:
            code=script(name)
            self.assertEqual(code.split('function render()')[0],js.split('function render()')[0])
            subprocess.run(['node','--check'],input=code.encode(),check=True)
        self.assertIn('let hdr=false;',script(force=True))
        self.assertNotIn('Wrong test branch',script())

    def test_zero_is_linear(self):
        js=source('plain')
        terrain,lens=js.split('scene.add(sand);')
        a,b=shaders(terrain,lens,'linear')
        expected=d3_10_hdr.apply(js,0.)
        for key in ('max(rgb,vec3(0.))','sum+=s;','sum/float(samples)'):
            self.assertIn(key,a+b)
            self.assertIn(key,expected)
        self.assertIn('HalfFloatType',expected)
        self.assertIn('vec3(1.),0.0)',expected)

    def test_known_fields(self):
        self.assertTrue(all(v>.001 for v in fixtures.controls().values()))
        c=np.array([[.18,.18,.18],[0.,0.,0.],[2.,8.,1.]])
        np.testing.assert_allclose(tone('probe',c),c/(1+c))
        np.testing.assert_allclose(tone('partial',c),c/(1+c*(.9,.93,.9325)))
        np.testing.assert_allclose(tone('agx',[1,0,0]),[.723276,.105847,.066736],atol=2e-6)
        self.assertGreater(abs(.18**(1/2.2)-.18**(1/2.2**2)),.2)

    def test_exposure(self):
        ramp=np.geomspace(.00001,1024,20000)[:,None]*np.ones(3)
        for name in CURVES:
            c=tone(name,ramp)
            self.assertTrue(np.isfinite(c).all() and (c>=0).all())
            self.assertTrue((np.diff(c,axis=0)>=-1e-10).all())
            self.assertGreater(float(c[-1].min()),.98)
            s=read('curves')[name]
            means=[s[tag]['mean'] for tag in ('low','fixed','high')]
            self.assertTrue(means[0]<means[1]<means[2])
            self.assertLess(abs(s['matched']['mean']-read('storage')['plain']['runs']['byte']['display']['mean']),.5)
            self.assertLess(max(s[t]['max_code_error'] for t in ('fixed','matched','low','high')),1.)

    def test_targets(self):
        d=read('reading')
        self.assertFalse(d['shipped']['floating'])
        self.assertEqual(d['shipped']['redBits'],8)
        self.assertEqual(d['corrected']['redBits'],16)
        self.assertTrue(d['corrected']['floating'])
        self.assertGreater(d['corrected']['peak'],10.)
        self.assertEqual(read('browser')['forced']['changed_pixels'],0)
        self.assertLess(read('browser')['supported']['native_mae'],.5)

    def test_precision(self):
        data=read('storage')['plain']['runs']
        for stage in ('raw','lens'):
            self.assertLess(data['linear'][stage]['relative'],.001)
            self.assertGreater(data['byte'][stage]['relative'],.001)
        self.assertLess(data['root32']['raw']['relative'],1e-6)
        self.assertGreater(data['root32']['lens']['relative'],.02)
        self.assertEqual(read('fixtures')['summary']['linear16']['passed'],24)

    def test_highlight_tradeoff(self):
        curves=read('curves')
        self.assertEqual(curves['partial']['fixed']['rails'],0)
        self.assertGreater(curves['partial']['high']['rails'],.001*2048*1152)
        self.assertEqual(curves['probe']['high']['rails'],0)
        goal=read('storage')['plain']['runs']['byte']['display']
        for key in ('aces','agx'):
            self.assertLess(curves[key]['matched']['hollow'][0],goal['hollow'][0]-5)
        self.assertGreater(curves['knee']['matched']['warm'],goal['warm']+5)
        self.assertEqual(curves['knee']['matched']['rails'],0)

    def test_cache(self):
        with TemporaryDirectory() as folder:
            root=Path(folder)
            p=root/'plain'
            p.mkdir()
            for key in ['linear-lens.npy','byte.png']:
                (p/key).write_bytes(b'fixture')
            def check(name='original'):
                obs=observation(root,name)
                return run_group(root,{name:(job,obs)})[name].reused
            # Exercise real SRR without rendering large targets.
            with patch.object(job,'check',return_value={'ok':True}) as draw:
                self.assertFalse(check())
                self.assertTrue(check())
                self.assertFalse(check('plain'))
                with patch('operators.glsl',return_value='different effective GLSL'):
                    self.assertFalse(check())
                    self.assertTrue(check('plain'))
                (p/'linear-lens.npy').write_bytes(b'changed')
                self.assertFalse(check())
                self.assertTrue(check())
                with patch.object(d3_10_hdr,'apply',return_value='changed module'):
                    self.assertFalse(check('plain'))
                self.assertEqual(draw.call_count,5)


if __name__=='__main__':
    unittest.main()
