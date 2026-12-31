"""Executable checks of optics, generated pages, SRR keys and the decision gates."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from srr import run_group
import build
from capture import sha
from modules.d3_09_occlusion import apply
import run
from visibility import SIZE,scene,evaluate


def evidence(file):
    return json.loads((Path('evidence')/(file+'.json')).read_text())


class Controls(unittest.TestCase):
    def test_isolated_sources(self):
        js,page = build.study()
        self.assertEqual(build.make('original'),js)
        self.assertEqual(build.make('probe'),apply(js,1.0))
        with self.assertRaises(ValueError):
            build.make('D3-12')
        outputs = evidence('frames')
        self.assertEqual(len(outputs),23)
        for n,rec in outputs.items():
            code = build.make(n)
            self.assertEqual(sha(code.encode()),rec['source'])
            self.assertEqual(code.split('  // A pair of horizons')[0],js.split('  // A pair of horizons')[0])
            self.assertEqual(rec['top'],outputs['original']['top'])
            self.assertEqual(rec['mineral'],outputs['original']['mineral'])
            self.assertEqual(rec['sun']==outputs['original']['sun'],n not in ('low','high','openSun','noGain','noHeight'))
            self.assertEqual(code[code.index('  const scale='):],js[js.index('  const scale='):])
        for n,rec in evidence('browser').items():
            self.assertEqual(sha(page.replace(js,build.make(n)).encode()),rec['page'])
            self.assertLess(rec['mean'],1)
        self.assertEqual(evidence('browser')['original']['public_changed'],0)

    def test_real_kernel_obstruction_and_edge(self):
        methods = ['original','probe',*build.FIRST,'dense','lattice','fan']
        with tempfile.TemporaryDirectory() as tmp:
            center = SIZE*SIZE//2
            idx = np.array([center,0,1,SIZE,SIZE*SIZE-1],np.int32)
            flat = evaluate(Path(tmp),scene('flat',0),idx,methods)
            for values in flat.values():
                np.testing.assert_array_equal(values,1)
            slit = evaluate(Path(tmp),scene('slit',0),idx,methods)
            for key in methods:
                self.assertLess(slit[key][0],.85)
            wall = scene('flat',0)
            wall[:,1] = 8
            values = evaluate(Path(tmp),wall,idx,methods)
            self.assertEqual(values['original'][1],1)
            self.assertLess(values['lattice'][1],.85)
            self.assertAlmostEqual(values['lattice'][-1],1)
            np.testing.assert_allclose(values['lattice'],values['dense'],atol=1.e-6)

    def test_failures_discriminate(self):
        d = evidence('sky')
        for n in ('lattice','fan'):
            self.assertLess(d[n]['real']['mae'],.05)
            self.assertLess(d[n]['rotation'],.05)
            self.assertLess(d[n]['scenes']['wall']['center_mae'],.04)
            self.assertLess(d[n]['scenes']['slit']['center_mae'],.04)
            for other in ('original','probe','constant'):
                self.assertLess(d[n]['real']['matched'],d[other]['real']['matched'])
                self.assertLess(d[n]['mae'],d[other]['mae'])
        self.assertLess(d['equivalence'],1.e-6)
        self.assertGreater(d['constant']['scenes']['slit']['center_mae'],.15)
        self.assertGreater(d['horizon']['scenes']['wall']['center_mae'],.1)
        self.assertGreater(d['short']['scenes']['hollow']['center_mae'],.15)
        self.assertGreater(d['rays']['rotation'],.05)

    def test_contrast_and_detail(self):
        data = evidence('frames')
        for phase in ('sharp','focus'):
            def scores(n):
                return data[n][phase]['matched']
            baseline = scores('original')
            for name in ('gradeOnly','lattice','separate'):
                self.assertLess(scores(name)['contrast']/baseline['contrast'],.85)
            self.assertGreaterEqual(scores('graded')['contrast']/baseline['contrast'],.85)
            self.assertGreaterEqual(scores('graded')['well']['detail']/baseline['well']['detail'],.9)
            self.assertLess(scores('graded')['black']-baseline['black'],.001)
            self.assertEqual(data['dense'][phase]['hash'],data['lattice'][phase]['hash'])
            self.assertGreater(scores('graded')['well']['mean'],baseline['well']['mean'])
            self.assertLess(scores('graded')['lit']['detail'],baseline['lit']['detail'])

    def test_published_plates(self):
        for name in ('first','choice','controls','distance','views','targets','original','fan','lattice','graded'):
            with Image.open(Path('evidence')/(name+'.webp')) as image:
                image.load()
                self.assertGreater(image.width,800)

    def test_checkpoint_invalidation(self):
        # Change generated source under a constant job name, then change runtime only.
        with tempfile.TemporaryDirectory() as tmp,patch.object(run,'check',return_value={'ok':True}) as checker:
            def submit(env):
                obs = run.inputs('lattice',env)
                return run_group(tmp,{'same':(run,obs)})['same']
            self.assertFalse(submit({'node':'old'}).reused)
            self.assertTrue(submit({'node':'old'}).reused)
            self.assertFalse(submit({'node':'new'}).reused)
            with patch.object(build,'make',return_value=build.make('half')):
                self.assertFalse(submit({'node':'old'}).reused)
            self.assertEqual(checker.call_count,3)
            (Path(tmp)/'piece').write_text('modified')
            with self.assertRaises(ValueError):
                run.verify(Path(tmp),{'piece':sha(b'original')})
