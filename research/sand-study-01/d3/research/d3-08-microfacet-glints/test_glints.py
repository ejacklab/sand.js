"""Regression checks for the archived study. The last test needs the private runner."""
from importlib.util import find_spec
import json
from pathlib import Path
from statistics import median
import subprocess
import re
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from models import HERE, D3, MAIN, MICRO, study, source, d3_08_glints
from capture import sha
from checks import verified
from motion import metrics, H, W, DIAGNOSTIC_SHA, packed


E = HERE/"evidence"


def report(key):
    return json.loads((E/(key+".json")).read_text())


def passes(x,point):
    return (x["rms"]<=.9*point["rms"] and x["motion"]<=.9*point["motion"]
            and .85<=x["ratio"]<=1.15 and x["retained"]>=.75 and x["false"]<=point["false"]
            and x["matched"] is not None and x["matched"]<point["matched"])


class Study(unittest.TestCase):
    def test_effective_scripts(self):
        original,page = study()
        self.assertEqual(original,source("original"))
        self.assertEqual(source("probe"),d3_08_glints.apply(original,1.))
        env = report("controls")["environment"]
        for name,digest in env["helpers"].items():
            verified(D3/name,digest)
        verified(D3.parent/"Sand-Study-01.png",env["original"])
        cases = {}
        for wave in ("controls","models","refine"):
            for name,row in report(wave)["frames"].items():
                self.assertEqual(row,cases.setdefault(name,row))
                self.assertEqual(row["alpha"],cases["original"]["alpha"])
                self.assertEqual(row["scene"],cases["original"]["scene"])
        for k,v in cases.items():
            js = source(k)
            self.assertEqual(sha(js.encode()),v["script_sha"])
            self.assertEqual(page.replace(original,js).count(js),1)
            subprocess.run(["node","--check"],input=js.encode(),check=True)
        self.assertEqual(len(cases),10)

    def test_guards(self):
        js,page = study()
        for n in ("probe","ellipse","quad","facets","limited"):
            for count in (0,2):
                with patch("models.study",return_value=(js.replace(MICRO,MICRO*count),page)):
                    with self.assertRaises(ValueError):
                        source(n)

    def test_packed_glint_inputs(self):
        # Check native and supersampled paths. Negative red is invalid for
        # pow(x, 1.3), and the authored visibility may legitimately exceed 1.
        for name in ("original", "limited", "ellipse", "facets", "probe"):
            text = packed((name,))
            self.assertIn("max(sunVis,0.)*pow(max(mat.r,0.),1.3)",text)
            self.assertNotIn("pow(mat.r,1.3)",text)
        self.assertIn("clamp(mat.r+mx*x+my*y,0.,1.)",packed(("quad",)))
        self.assertIn("float glint=0.",packed(("off",)))
        with patch("motion.source",return_value=source("off")):
            with self.assertRaises(ValueError):
                packed(("original",))

    def test_reject_stale_motion(self):
        import follow
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for record in ({}, {"diagnostic_sha":"stale"}):
                (folder/"motion.json").write_text(json.dumps(record))
                with self.assertRaisesRegex(ValueError,"Changed diagnostic"):
                    follow.main(folder)

    def test_range_check(self):
        from range_check import CASES
        data = report("range")
        self.assertEqual(data["diagnostic_sha"],DIAGNOSTIC_SHA)
        self.assertEqual(data["runner_sha"],sha((HERE/"range_check.py").read_bytes()))
        self.assertEqual(data["native_sha"],sha(packed(CASES).encode()))
        self.assertEqual(data["reference_sha"],sha(packed(("original","facets")).encode()))
        self.assertEqual(data["scene"],report("motion")["scene"])
        self.assertEqual([r["factor"] for r in data["rows"]],[1.4,1.45,1.5,1.6])
        for row in data["rows"]:
            self.assertGreaterEqual(row["minimum_before_clamp"],-1e-5)
            for scores in row["scores"].values():
                self.assertTrue(np.isfinite(list(scores.values())).all())
        for row,expected in zip(data["rows"], (True, True, False, False), strict=True):
            scores = row["scores"]
            self.assertEqual(passes(scores["limited"],scores["original"]),expected)
        self.assertLess(data["rows"][2]["scores"]["limited"]["retained"],.75)
        last = data["rows"][-1]
        self.assertEqual(last["clip"],[2000,18000])
        self.assertLess(last["scores"]["limited"]["retained"],.75)
        self.assertLess(last["scores"]["limited"]["ratio"],.85)

    def test_defects(self):
        ref = np.zeros((5,H,W))
        ref[:,45,30] = .4
        ref[:,80,60] = [.4,.1,.3,.1,.4]
        point = ref.copy()
        point[:,100,80] = .3
        base = metrics(point,ref)
        self.assertEqual(base["false"],5)
        self.assertEqual(base["isolated"],13)
        self.assertEqual(base["motion"],0.)
        self.assertTrue(passes(metrics(ref,ref),base))
        self.assertFalse(passes(metrics(np.zeros_like(ref),ref),base))
        self.assertFalse(passes(metrics(.5*ref,ref),base))
        self.assertGreater(metrics(ref[::-1].copy()+np.arange(5)[:,None,None]*.01,ref)["motion"],0.)
        self.assertGreater(metrics(np.roll(ref,1,axis=0),ref)["motion"],0.)

    def test_motion_and_rejection(self):
        data = report("motion")["results"]
        for view,r in data.items():
            original = r["original"]
            self.assertEqual(r["ref8"]["rms"],0.)
            self.assertLess(r["ref4"]["rms"],.1*original["rms"])
            self.assertLess(r["dim"]["motion"],original["motion"])
            self.assertAlmostEqual(r["dim"]["matched"],original["matched"])
            for name in ("off","probe","ellipse","quad","facets","dim"):
                self.assertFalse(passes(r[name],original),(name,view))

    def test_recompute_finalist(self):
        for view,case in report("follow")["views"].items():
            p = E/("check-"+view+".npz")
            verified(p,case["sha"])
            with np.load(p) as arrays:
                target = arrays["ref8"].astype(float)
                point = arrays["original"].astype(float)
                candidate = arrays["limited"].astype(float)
            self.assertEqual(target.shape,(5,160,240))
            self.assertTrue(np.all(candidate<=point+1e-6))
            for n,x in (("limited",candidate),("original",point)):
                r = metrics(x,target)
                self.assertEqual(r,case["score"][n])
                error = x-target
                self.assertAlmostEqual(np.linalg.norm(error[1:]-error[:-1])/np.sqrt(4*H*W),r["motion"])
            scores = case["score"]
            self.assertTrue(passes(scores["limited"],scores["original"]),view)
            for key in ("rms","motion"):
                self.assertLess(scores["limited"][key],scores["equalMeanPoint"][key])
            if view=="far":
                bright = target[0]>=.1
                self.assertLess((candidate[0,bright]>=target[0,bright]*.5).mean(),.75)

    def test_native_and_focus(self):
        record = report("refine")["frames"]
        im = np.array(Image.open(D3.parent/"Sand-Study-01.png").convert("RGB"))
        self.assertEqual(sha(im.tobytes()),record["original"]["rgb"])
        for n in ("probe","limited"):
            rgb = np.array(Image.open(E/(n+".webp")).convert("RGB"))
            self.assertEqual(sha(rgb.tobytes()),record[n]["rgb"])
            info = report("frames")[n]
            self.assertEqual(int((rgb.max(2)==255).sum()),info["clipped"])
            y = rgb[350:400,515:770]@[.2126,.7152,.0722]
            self.assertAlmostEqual(y.std(),info["hollow_std"])
        base,final = [report("frames")[k] for k in ("original","limited")]
        self.assertGreaterEqual(final["points"],.75*base["points"])
        for k in ("bank","hollow_std"):
            self.assertLessEqual(abs(final[k]/base[k]-1),.05)
        self.assertLessEqual(final["clipped"]-base["clipped"],.001*2048*1152)

    def test_timing_and_signal(self):
        t = report("timing")
        verified(E/"timing.npz",t["crops_sha"])
        with np.load(E/"timing.npz") as crops:
            for n,r in t["results"].items():
                self.assertEqual(len(r["ms"]),5)
                self.assertEqual(median(r["ms"]),r["median"])
                self.assertEqual(max(r["ms"]),r["p95"])
                for suffix in ("raw","focus"):
                    arrays = [crops[k+suffix].astype(float) for k in (n,"off")]
                    if suffix=="raw":
                        arrays = [x*x/(255*255*.45) for x in arrays]
                    signal = (arrays[0]-arrays[1])@[.2126,.7152,.0722]
                    self.assertAlmostEqual(float(np.mean(np.diff(signal,axis=0)**2)**.5),
                                           r[suffix]["rms_change"])

    def test_crop_projection(self):
        # At most half a code from the off input and half on final quantization.
        with np.load(E/"timing.npz") as t, np.load(E/"check-middle.npz") as direct:
            base = t["offraw"][...,0].astype(float)
            for name in ("original","limited"):
                raw = t[name+"raw"][...,0].astype(float)
                def mismatches(light):
                    predicted = np.minimum(255.,255.*np.sqrt((base/255.)**2+.45*light))
                    return int((np.abs(predicted-raw)>1.01).sum())
                self.assertEqual(mismatches(direct[name]),0)
                self.assertGreater(mismatches(np.roll(direct[name],1,axis=2)),100)
                self.assertGreater(mismatches(direct[name][::-1]),100)

    def test_viewer_crops(self):
        script = re.search(r"<script>(.+?)</script>",(HERE/"compare.html").read_text(),re.S)[1]
        subprocess.run(["node","--check"],input=script.encode(),check=True)
        t = report("timing")
        for suffix,name,w,h in [("raw","encoded",240,160),("focus","focused",162,108)]:
            with np.load(E/"timing.npz") as crops, Image.open(E/(name+".webp")) as plate:
                for i,n in enumerate(t["order"]):
                    for j,img in enumerate(crops[n+suffix]):
                        x,y = 150+j*(w+8),42+i*(h+8)
                        np.testing.assert_array_equal(plate.crop((x,y,x+w,y+h)),img)
        with Image.open(E/"motion.webp") as plate, np.load(E/"check-middle.npz") as arrays:
            for i,n in [(0,"ref8"),(1,"original"),(7,"limited")]:
                for j,v in enumerate(arrays[n]):
                    x,y = 150+j*248,42+i*168
                    gray = np.rint(255*np.sqrt(np.clip(v/.5,0,1))).astype("uint8")
                    np.testing.assert_array_equal(plate.crop((x,y,x+240,y+160)).getchannel(0),gray)

    @unittest.skipUnless(find_spec("srr"),"external SRR required")
    def test_checkpoint_selection(self):
        import frame
        from run import job,run_group
        # Use real job serialization and SRR. Only the GPU work is replaced.
        def receipt(obs):
            script = verified(Path(obs["folder"])/obs["script"],obs["sha"])
            return dict(compiled=sha(script))
        with tempfile.TemporaryDirectory() as tmp, patch.object(frame,"check",receipt):
            folder = Path(tmp)
            def execute(probe,scale=1):
                jobs = {n:job(folder,n,js,{"scale":scale}) for n,js in
                        [("off",source("off")),("probe",probe)]}
                r = run_group(folder,jobs,max_workers=1)
                self.assertEqual(r["probe"].result["compiled"],sha(probe.encode()))
                return r["off"].reused,r["probe"].reused
            js = source("probe")
            mutant = js.replace("/24.;","/10.;")
            self.assertNotEqual(js,mutant)
            self.assertEqual(execute(js),(False,False))
            self.assertEqual(execute(js),(True,True))
            self.assertEqual(execute(mutant),(True,False))
            self.assertEqual(execute(mutant),(True,True))
            self.assertEqual(execute(mutant,2),(False,False))


if __name__ == "__main__":
    unittest.main()
