import json
import os
from pathlib import Path
import shutil
import unittest

import numpy as np
from PIL import Image
from sky import HERE, D3, source, plan, WAVES
from capture import sha

ARCHIVE = HERE/'evidence'
ROWS = json.loads((ARCHIVE/'metrics.json').read_bytes())


class Archive(unittest.TestCase):
    def test_hashes(self):
        hashes=json.loads((ARCHIVE/'hashes.json').read_bytes())
        self.assertEqual(set(hashes)|{'hashes.json'},set(p.name for p in ARCHIVE.iterdir()))
        for p,value in hashes.items():
            self.assertEqual(sha((ARCHIVE/p).read_bytes()),value,p)

    def test_identity(self):
        self.assertEqual(set(ROWS),set().union(*WAVES.values()))
        for wave,names in WAVES.items():
            for n in names:
                self.assertEqual(sha(source(n,plan(wave)).encode()),ROWS[n]['shader'])
                self.assertEqual(ROWS[n]['alpha'],ROWS['original']['alpha'])

    def test_remeasure(self):
        for n in ('original','pilot','valley','valleyMatch','soft','softMatch','balanced','gradient'):
            path=D3.parent/'Sand-Study-01.png' if n=='original' else ARCHIVE/(n+'.webp')
            pixels=np.asarray(Image.open(path).convert('RGB'))
            self.assertEqual(sha(pixels.tobytes()),ROWS[n]['rgb'])
            gray=np.einsum('ijk,k->ij',pixels,[.2126,.7152,.0722])
            self.assertAlmostEqual(gray[350:400,515:770].mean(),ROWS[n]['H']['mean'])
            for key,p in [('I',gray[345:405,500:700]),('F',gray[250:400,1300:1600])]:
                detail=(abs(p[1:]-p[:-1]).mean()+abs(p[:,1:]-p[:,:-1]).mean())*.5
                self.assertAlmostEqual(detail,ROWS[n][key]['D'])

    def test_pilot(self):
        self.assertAlmostEqual(ROWS['original']['H']['mean'],33.549,delta=.01)
        self.assertAlmostEqual(ROWS['pilot']['H']['mean'],39.787,delta=.01)
        self.assertAlmostEqual(ROWS['pilot']['I']['percent'],13.6,delta=.1)
        self.assertAlmostEqual(ROWS['pilot']['F']['percent'],-5.9,delta=.1)
        self.assertAlmostEqual(ROWS['pilot']['changed']*100,97.5,delta=.1)

    def test_matched(self):
        a,b=ROWS['valley'],ROWS['valleyMatch']
        self.assertLessEqual(abs(a['H']['mean']-b['H']['mean']),.5)
        self.assertGreaterEqual(a['I']['D']/a['H']['mean'],1.02*b['I']['D']/b['H']['mean'])
        self.assertTrue(all(a['screens'].values()))
        for case in ('valleyMatch','soft','balanced','pilot','horizon'):
            self.assertFalse(all(ROWS[case]['screens'].values()))

    def test_boundary(self):
        for case in ('sh','horizon','gradient','valley'):
            for x in (-.01,1.01,float('nan')):
                with self.assertRaises(ValueError):
                    source(case,x)


@unittest.skipUnless(os.getenv('SKY_RUN'),'Needs completed SRR render folder')
class Runtime(unittest.TestCase):
    folder=Path(os.getenv('SKY_RUN','.')).resolve()

    def test_cache(self):
        from run import jobs
        from srr import run_group
        from unittest.mock import patch
        import render
        from tempfile import mkdtemp
        for wave in WAVES:
            rows=run_group(self.folder,jobs(self.folder,wave),max_workers=1)
            self.assertTrue(all(r.reused for r in rows.values()))
        # Counter-only checker isolates actual SRR invalidation from rendering.
        from run import job,environment
        folder=Path(mkdtemp(dir=self.folder))
        env=environment()
        with patch.object(render,'check',return_value={'ok':True}) as counter:
            for value,e,reuse in [(.75,env,False),(.75,env,True),(.5,env,False),
                                  (.5,dict(env,node='different'),False)]:
                pair=job(folder,'valley',source('valley',value),e)
                row=run_group(folder,{'valley':pair},max_workers=1)['valley']
                self.assertEqual(row.reused,reuse)
            self.assertEqual(counter.call_count,3)

    def test_substitution(self):
        from report import publish
        from tempfile import mkdtemp
        # Exercise real disk reads on a fresh, independent set of checkpoints.
        folder=self.folder/'repeat'
        keep=Path(mkdtemp(dir=folder))
        target=folder/'pilot-focus.png'
        target.rename(keep/'original-copy.png')
        try:
            shutil.copyfile(folder/'original-focus.png',target)
            for mode in ('measure','panels','report'):
                with self.assertRaisesRegex(ValueError,'Artifact mismatch .*pilot-focus'):
                    publish(folder,keep/'bad',mode)
                self.assertFalse((keep/'bad').exists())
        finally:
            target.rename(keep/'substitute.png')
            (keep/'original-copy.png').rename(target)

    def test_competing(self):
        from measure import frames
        from tempfile import mkdtemp
        folder=self.folder/'repeat'
        path=folder/'original-duplicate.json'
        shutil.copyfile(next(folder.glob('original-*.json')),path)
        try:
            with self.assertRaisesRegex(ValueError,'competing'):
                list(frames(folder,['pilot']))
        finally:
            path.rename(Path(mkdtemp(dir=folder))/path.name)

    def test_consistency(self):
        from report import metrics
        fresh=metrics(self.folder)
        for n,row in fresh.items():
            self.assertGreater(row['seconds'],0)
            self.assertEqual({k:v for k,v in row.items() if k!='seconds'},
                             {k:v for k,v in ROWS[n].items() if k!='seconds'})

    def test_stale(self):
        from report import publish
        from tempfile import mkdtemp
        from unittest.mock import patch
        import measure
        folder=self.folder/'repeat'
        dest=Path(mkdtemp(dir=folder))/'invalid'
        with patch.object(measure,'plan',return_value=.125):
            with self.assertRaisesRegex(ValueError,'Stale'):
                publish(folder,dest,'report')
        self.assertFalse(dest.exists())

    def test_record(self):
        from measure import frames
        from tempfile import mkdtemp
        folder=self.folder/'repeat'
        path,=folder.glob('original-*.json')
        keep=Path(mkdtemp(dir=folder))
        path.rename(keep/'saved.json')
        try:
            row=json.loads((keep/'saved.json').read_bytes())
            row['result']['seconds']=0
            path.write_text(json.dumps(row))
            with self.assertRaisesRegex(ValueError,'Saved evidence changed'):
                list(frames(folder,['pilot']))
        finally:
            path.rename(keep/'altered.json')
            (keep/'saved.json').rename(path)
