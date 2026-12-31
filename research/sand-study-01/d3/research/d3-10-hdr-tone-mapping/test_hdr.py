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
from measure_hdr import CURVES, native, browser_inputs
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


class ReportInputs(unittest.TestCase):
    """Run real SRR checkpoints with small stand-ins for the renderer outputs."""

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def save(self, folder, name, result, **obs):
        with patch.object(job, 'check', return_value=result):
            return run_group(folder, {name: (job, obs)})[name].path

    def test_changed_highlight_image_and_lens(self):
        plain = {'linear-lens.npy': sha(b'lens'), 'byte.png': sha(b'control')}
        self.save(self.root, 'plain', plain)
        (self.root/'partial').mkdir()
        image = self.root/'partial/high.png'
        image.write_bytes(b'partial')
        self.save(self.root, 'partial', {'high.png': job.digest(image)},
                  effective=['shader', *plain.values()])
        self.assertEqual(native(self.root, 'partial', 'high.png').read(), b'partial')
        image.write_bytes(b'full')
        with self.assertRaisesRegex(ValueError, 'Artifact mismatch.*high.png'):
            native(self.root, 'partial', 'high.png')
        (self.root/'plain').mkdir()
        (self.root/'plain/linear-lens.npy').write_bytes(b'swapped')
        with self.assertRaisesRegex(ValueError, 'Artifact mismatch.*linear-lens'):
            native(self.root, 'plain', 'linear-lens.npy')

    def test_mixed_runs_and_ambiguous_records(self):
        plain = {'linear-lens.npy': sha(b'lens'), 'byte.png': sha(b'control')}
        self.save(self.root, 'plain', plain)
        self.save(self.root, 'partial', {}, effective=['shader', sha(b'other'), plain['byte.png']])
        with self.assertRaisesRegex(ValueError, 'different lens'):
            native(self.root, 'partial', 'high.png')
        self.save(self.root, 'plain', plain, version=2)
        with self.assertRaisesRegex(ValueError, 'Expected one SRR record'):
            native(self.root, 'plain', 'byte.png')

    def test_checkpoint_result_changed(self):
        path = self.save(self.root, 'plain', {'byte.png': sha(b'original')})
        data = json.loads(path.read_text())
        data['result']['byte.png'] = sha(b'changed')
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'Saved evidence changed'):
            native(self.root, 'plain', 'byte.png')

    def test_browser_uses_recorded_frames_including_forced(self):
        folder = self.root/'browser'
        reference = None
        for name in ('baseline', 'D3-10'):
            digest = sha(name.encode())
            filename = f'{name}-{digest[:16]}.png'
            self.save(folder, name, dict(png=filename, png_sha=digest),
                      reference=reference, amount=1)
            (folder/filename).write_bytes(name.encode())
            reference = dict(file=filename, sha=digest)
        (folder/'baseline-stray.png').write_bytes(b'unrelated')
        validated = self.root/'validated'
        results = {}
        for name in ('supported', 'forced', 'knee', 'probe'):
            results[name] = dict(png=sha(name.encode()))
            self.save(validated, name, results[name])
            (validated/(name+'.png')).write_bytes(name.encode())
        summary = validated/'capability.json'
        summary.write_text(json.dumps(results))
        _, frames = browser_inputs(self.root)
        self.assertEqual(frames['baseline'], b'baseline')
        summary.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'Capability results'):
            browser_inputs(self.root)
        summary.write_text(json.dumps(results))
        (validated/'forced.png').write_bytes(frames['supported'])
        with self.assertRaisesRegex(ValueError, 'Artifact mismatch.*forced.png'):
            browser_inputs(self.root)


if __name__=='__main__':
    unittest.main()
