"""Public checks for the archived results. No SRR installation or GPU required."""
import json
from functools import cache
from math import ceil
import re
from statistics import median
import subprocess
import unittest

import numpy as np
from PIL import Image
from setup04 import HERE, D3
from build import build
from capture import sha
from checks import verified
from experiment import study
from modules import d3_04_atmosphere
from render import source
from terrain import FRAG, VERT
from variants import apply, CASES, LANDSCAPES, OUTPUT

EVIDENCE = HERE/"evidence"


def record(name):
    return json.loads((EVIDENCE/(name+".json")).read_text())


def pixels(name):
    with Image.open(EVIDENCE/(name+".webp")) as im:
        return np.asarray(im.convert("RGB"))


@cache
def cases():
    rows = {}
    for wave in ("models","interactions","refine","weather","simplify"):
        for key, item in record(wave)["results"].items():
            if rows.setdefault(key,item) != item:
                raise ValueError("Conflicting observation "+key)
    return rows


class Evidence(unittest.TestCase):
    def test_sources_and_isolation(self):
        js, original = study()
        self.assertEqual(build("study","clear"),original)
        for model, amount in [("probe50",.5),("probe100",1.)]:
            self.assertEqual(source("study",model,"normal"),d3_04_atmosphere.apply(js,amount))
        for path, digest in record("models")["environment"]["helpers"].items():
            verified(D3/path,digest)
        self.assertEqual(len(cases()),26)
        for key, row in cases().items():
            scene, control, model = key.split("-")
            self.assertEqual(sha(source(scene,model,control).encode()),row["script_sha"],key)
            self.assertEqual(row["scene_sha"],cases()[scene+"-normal-clear"]["scene_sha"])
            self.assertLess(row["clip_pct"],.1)

    def test_anchor_guards(self):
        for scene, template, anchor, names in (("study",study()[0],OUTPUT,CASES),
                                                ("dunes",FRAG,"// AIR",LANDSCAPES)):
            for name in names[1:]:
                for count in (0,2):
                    with self.assertRaises(ValueError):
                        apply(template.replace(anchor,anchor*count),scene,name)
            with self.assertRaises(ValueError):
                apply(template,scene,"unknown")

    def test_scale(self):
        sample = record("scale")
        self.assertEqual(sample["scene"],cases()["study-normal-clear"]["scene_sha"])
        for r in sample["results"].values():
            units = np.asarray(r["units"])
            self.assertEqual(r["above_onset_pct"],100.)
            self.assertGreater(units.min(),4200.)
            np.testing.assert_allclose(r["metres"],units/5400)
            np.testing.assert_allclose(r["T_probe50"],np.exp(-.000045*(units-4200.)))
            for km, transmission in r["T_uniform"].items():
                np.testing.assert_allclose(transmission,.05**(units/(5400.*float(km))))

    def test_export(self):
        for model in CASES:
            page = build("study",model)
            self.assertEqual(page.count(source("study",model,"normal")),1)
        page = build("dunes","one")
        row = cases()["dunes-normal-one"]
        report = subprocess.check_output(["node", HERE/"check_page.cjs"],input=page.encode())
        self.assertEqual(json.loads(report),dict(size=[1536,864],scene=row["scene_sha"],
                         fragment=row["script_sha"],vertex=sha(VERT.encode())))

    def test_close_archive(self):
        rows = cases()
        with Image.open(D3.parent/"Sand-Study-01.png") as im:
            original = np.asarray(im.convert("RGB"))
        self.assertEqual(sha(original.tobytes()),rows["study-normal-clear"]["rgb_sha"])
        # The first plate includes both measured rectangles at their native scale.
        for file, keys in (("close",["study-normal-"+n for n in CASES]),
                           ("interaction",["study-"+c+"-"+n for c in ("normal","dust","lens")
                                           for n in ("clear","probe50")])):
            plate = pixels(file)
            for i,key in enumerate(keys):
                top = 52+229*i
                crop = plate[top:top+220,178:720]
                if i==0:
                    np.testing.assert_array_equal(crop,original[235:455,303:845])
                luma = crop @ [.2126,.7152,.0722]
                rim = luma[10:50,212:467]
                hollow = luma[115:165,212:467]
                self.assertAlmostEqual(rim.mean()-hollow.mean(),rows[key]["contrast"],places=5)
                self.assertAlmostEqual(hollow.std(),rows[key]["std"],places=5)

    def test_dunes_archive(self):
        with Image.open(EVIDENCE/"ranges.png") as im:
            zones = np.asarray(im)
        self.assertEqual(np.bincount(zones.ravel()).tolist(),[269495,517400,392718,87668,59823])
        clear = pixels("clear")
        self.assertEqual(clear.shape,(864,1536,3))
        rows = cases()
        for name in LANDSCAPES:
            data = pixels(name)
            row = rows["dunes-normal-"+name]
            self.assertEqual(sha(data.tobytes()),row["rgb_sha"],name)
            np.testing.assert_array_equal(data[zones==0],clear[zones==0])
            diff = np.abs(data.astype(int)-clear)
            self.assertAlmostEqual(diff.mean(),row["mae"],places=5)
            self.assertEqual(int((diff.max(2)>0).sum()),row["changed"])
            y = (data.astype(np.int32) @ [2126,7152,722])/10000.
            for label, n in [("near",1),("middle",2),("far",4)]:
                mask = zones==n
                horizontal = np.abs(y[:,1:]-y[:,:-1])[mask[:,1:] & mask[:,:-1]]
                vertical = np.abs(y[1:]-y[:-1])[mask[1:] & mask[:-1]]
                self.assertEqual(row[label]["n"],int(mask.sum()))
                self.assertAlmostEqual((horizontal.mean()+vertical.mean())*.5,
                                       row[label]["detail"],places=5,msg=name)

    def test_simplification(self):
        samples = record("single-colors")
        for suffix, km in [("",15),("5",5),("50",50)]:
            result = samples[str(1000*km)]
            self.assertLessEqual(result["results"]["one"+suffix]["max"],1)
            a,b = [pixels(n+suffix).astype(int) for n in ("one","directional")]
            delta = np.abs(a-b)
            self.assertEqual(delta.max(),result["one_vs_two"]["max"])
            self.assertEqual((delta.max(2)>0).sum(),result["one_vs_two"]["pixels"])
            self.assertAlmostEqual(delta.mean(),result["one_vs_two"]["mae"],places=5)

    def test_timings(self):
        for file in ("timing-study","timing-dunes","timing-reduced","timing-fragments","timing-repeat"):
            report = record(file)
            control = report["results"]["clear"]["ms"]
            for name, row in report["results"].items():
                t = row["ms"]
                diagnostic = "max_code" in row
                self.assertEqual(len(t),len(report["order"])*(3 if diagnostic else 1))
                if diagnostic:
                    self.assertLessEqual(row["max_code"],1)
                    self.assertLess(row["mae"],.01)
                self.assertGreaterEqual(len(t),5)
                self.assertEqual(row["median_ms"],round(median(t),4))
                self.assertEqual(row["p95_ms"],sorted(t)[ceil(.95*len(t))-1])
                self.assertAlmostEqual(row["paired_ms"],median(a-b for a,b in zip(t,control)),4)

    def test_viewer(self):
        html = (HERE/"compare.html").read_text()
        rows = cases()
        base = rows["dunes-normal-clear"]
        script = re.search(r"<script>(.+?)</script>",html,re.S)[1]
        result = subprocess.check_output(["node",HERE/"check_viewer.cjs"],input=script.encode())
        frames = json.loads(result)
        self.assertCountEqual([f[0] for f in frames],LANDSCAPES)
        for name, _, near, far in frames:
            r = rows["dunes-normal-"+name]
            for label,number in (("near",near),("far",far)):
                self.assertEqual(number,round(100*r[label]["detail"]/base[label]["detail"],2))


if __name__ == "__main__":
    unittest.main()
