"""Run with D12_STATE pointing at the completed, single-writer scratch run."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from srr import run_group
from srr.checkpoints import digest
import evidence
import numeric
import publish
import run
from study12 import source,part,E,R
from methods import scan


class Controls(unittest.TestCase):
    def test_isolation(self):
        original = source('original')
        for name in evidence.NAMES:
            js = source(name)
            self.assertEqual(js.replace(part(js),''),original.replace(part(original),''))
        self.assertIn('pair+0.0*',source('zero'))
        self.assertIn('integral/30',source('fine'))
        self.assertIn('pair+0.5*',source('half'))
        with self.assertRaises(ValueError):
            scan('center',R,R)

    def test_cliff(self):
        for name in ('hard','center','disk5','adaptive'):
            js = numeric.PRE+'const W=4,H=4,raw=new Float32Array(16),tint=new Uint8Array(64);\n'
            js += numeric.kernel(name)+'\nprocess.stdout.write(Buffer.from(raw.buffer));'
            for h,expect in [(-10,1),(0,1),(10,0)]:
                a = np.zeros((4,4),np.float32)
                a[1,2] = h
                v = np.frombuffer(numeric.node(js,a),np.float32)
                self.assertEqual(v[9],expect,name)
                self.assertEqual(v[3],1)

    def test_cache_identity(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/'checker.py'
            module = SimpleNamespace(__file__=str(path),check=lambda o:dict(value=o['value']))
            def trial(code,v):
                path.write_text(code)
                item = run_group(root,{'trial':(module,dict(value=v))},max_workers=1)['trial']
                return item.reused
            self.assertFalse(trial('a',1))
            self.assertTrue(trial('a',1))
            self.assertFalse(trial('a',2))
            self.assertFalse(trial('b',2))


@unittest.skipUnless(os.getenv('D12_STATE'),'requires rendered evidence')
class Integrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ['D12_STATE']).resolve()
        cls.obs,cls.data = evidence.read(cls.root)

    @contextmanager
    def substitute(self,target,other):
        # Isolate a physical substitution in a private copy, retaining original paths in observations.
        path = self.root/target
        with TemporaryDirectory() as directory:
            tmp = Path(directory)/path.name
            tmp.write_bytes(path.read_bytes())
            tmp.write_bytes(other)
            read = Path.read_bytes
            with patch.object(Path,'read_bytes',lambda p:read(tmp if p==path else p)):
                yield

    def test_swap(self):
        with self.substitute('original/focus.png',(self.root/'probe/focus.png').read_bytes()):
            for fn in [publish.measure,publish.images,lambda p:publish.report(p,{})]:
                with self.assertRaisesRegex(ValueError,'Artifact mismatch'):
                    fn(self.root)

    def test_array(self):
        with self.substitute('original/visibility.f32',b'changed'):
            with self.assertRaisesRegex(ValueError,'Artifact mismatch'):
                publish.build(self.root,self.root/'blocked')
        with self.substitute('numeric/samples.npy',b'changed'):
            with self.assertRaisesRegex(ValueError,'Artifact mismatch'):
                publish.report(self.root,{})

    def test_record_and_mix(self):
        path, = self.root.glob('original-*.json')
        read = Path.read_text
        rec = json.loads(read(path))
        rec['inputs']['observations']['name']='probe'
        for msg in ('Saved evidence changed','Mixed inputs'):
            with patch.object(Path,'read_text',lambda p,**kw:json.dumps(rec) if p==path else read(p,**kw)):
                with self.assertRaisesRegex(ValueError,msg):
                    publish.measure(self.root)
            rec['checksum']=digest([rec['inputs'],rec['result']])
        with patch.object(Path,'glob',return_value=[path,path.with_name('original-0123456789abcdef.json')]):
            with self.assertRaisesRegex(ValueError,'exactly one'):
                publish.images(self.root)

    def test_reference(self):
        d = json.loads(self.data['metrics.json'])
        for n in ['center','adaptive','disk5']:
            self.assertEqual(d['fixtures']['flat'][n]['minimum'],1)
            self.assertEqual(d['fixtures']['grain'][n]['center'],0)
        self.assertLess(d['results']['partial']['convergence']['mae'],.005)
        self.assertLess(d['results']['partial']['disk5']['mae'],.01)
        self.assertGreater(d['results']['partial']['hard']['mae'],.1)
        w = json.loads(self.data['walls.json'])['summary']
        self.assertEqual(w['hard']['resolved'],0)
        self.assertEqual(w['disk5']['growing'],10)
        self.assertLess(w['disk5']['median_relative_error'],.1)
        self.assertGreater(w['probe']['median_relative_error'],1)
        for k in ['visibility.f32','sun.png','focus.png','sharp.png']:
            self.assertEqual(self.obs['frames']['original'][k],self.obs['frames']['zero'][k])
