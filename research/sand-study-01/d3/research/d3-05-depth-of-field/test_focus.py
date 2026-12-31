"""Regression checks for the camera, controls and the published optical evidence."""
import hashlib
import json
from pathlib import Path
import unittest

import numpy as np

import build
from aperture import focus_distance, projection_error, pupil
from interaction import handlers
from browser import CASES
from trials import KEYS, ROWS, RADII, tag, lens_key

EVIDENCE = Path("evidence")


def read(name):
    return json.loads((EVIDENCE/(name+".json")).read_text())


class Camera(unittest.TestCase):
    def test_focus_and_aperture(self):
        for row in ROWS:
            slope = (row-.5)*940.5/5400
            expected = 2160/(.4+slope*np.sqrt(.84))
            self.assertAlmostEqual(build.plane(row),expected)
            self.assertAlmostEqual(focus_distance(row),expected)
            self.assertLess(projection_error(pupil(32,32),expected),.01)
        for count in (32,128):
            offsets = pupil(32,count)
            self.assertEqual(len(np.unique(offsets,axis=0)),count)
            np.testing.assert_allclose(offsets.mean(axis=0),0,atol=1.e-9)
            np.testing.assert_allclose(offsets.T@offsets/count,256*np.eye(2),atol=1.e-9)
            np.testing.assert_allclose(pupil(16,count)*2,offsets)

    def test_controls_and_isolation(self):
        source,page = build.study()
        self.assertEqual(page.count(source),1)
        self.assertEqual(build.make(source,"original"),source)
        self.assertEqual(build.make(source,"prototype"),build.prototype(source,1.))
        for name in KEYS:
            mode,taps = lens_key(name)
            script = build.make(source,mode,32,taps)
            self.assertEqual(script.split("  const uniforms=")[0],source.split("  const uniforms=")[0])
            self.assertEqual(script.count("renderer.render(scene,eye)"),1)
            self.assertEqual(len(handlers(script)),7)
            if mode not in ("original","prototype","off"):
                self.assertIn("texelFetch(raw,pixel,0)",script)
                self.assertIn("uniforms.picked.value.set",script)
            if mode in ("linear","pyramid","guard","selective","closest","mixed","filtered","bounded_filter","combined_filter"):
                self.assertIn("generateMipmaps:true",script)
                self.assertNotIn("DECODE_SHADER",script)

    def test_bad_request(self):
        source = build.study()[0]
        for key,radius,count in (("other",32,32),("disc",-1,32),("layers",32,17)):
            with self.assertRaises(ValueError):
                build.make(source,key,radius,count)


class Evidence(unittest.TestCase):
    def test_focus_masks_and_replay(self):
        scores,events = read("results"),read("interaction")
        self.assertLessEqual(scores["depth"]["depth_max"],14.3)
        self.assertEqual(read("picking")["nearest"]["over_step"],0)
        self.assertEqual(set(scores["cases"]),{tag(y,r) for y in ROWS for r in RADII})
        for case in scores["cases"].values():
            self.assertEqual(set(case["methods"]),set(KEYS))
            for key in ("disc","disc-64","closest-64","masked-52","masked-64","filtered-52","bounded-52","bounded-64","bounded_filter-52",
                     "combined-52","combined-64","combined_filter-52"):
                self.assertLess(abs(case["methods"][key]["focus_gradient_ratio"]-1),.1)
        for key in KEYS:
            r = events["records"][key]
            self.assertTrue(r["repeat_exact"] and r["reset_exact"])
            self.assertGreaterEqual(len(r["ms"]),5)
            self.assertEqual(len(r["step_mae"]),16)
            if key not in ("off","original","prototype"):
                self.assertGreater(r["pick_changes"],0)

    def test_recommendation_across_all_focus_and_strength_pairs(self):
        for tag_name,case in read("results")["cases"].items():
            m = case["methods"]
            for taps in ("52","64"):
                with self.subTest(view=tag_name, taps=taps):
                    estimate = m["combined-"+taps]["128"]
                    disc = m["disc-"+taps]["128"]
                    self.assertLess(estimate["boundary"],disc["boundary"])
                    self.assertLess(estimate["crop"],m["original"]["128"]["crop"])
                    self.assertLess(estimate["boundary"],m["prototype"]["128"]["boundary"])

    def test_occlusion_counterexamples(self):
        targets = read("chart")
        closest = targets["closest-64"]
        self.assertEqual(targets["off"]["near_spread"],0)
        self.assertGreater(targets["disc-64"]["leak"],.005)
        self.assertLess(closest["leak"],.005)
        self.assertEqual(closest["empty_fraction"],0)
        self.assertLess(abs(closest["near_spread"]-closest["ideal_spread"]),.01)
        self.assertLess(abs(closest["energy"]-1),.05)
        self.assertLess(read("scale")["landscape"]["max_radius_px"],.5)


    def test_sharp_edge_against_textured_background(self):
        stripes = read("texture")["methods"]
        chart = read("chart")
        # The spatially uniform and striped cases should both preserve the focused lip.
        # An early radius-only fix passes the former and fails the latter.
        self.assertGreater(stripes["silhouette-52"]["adjacent"]["mae"],.1)
        for key in ("masked-52","masked-64","filtered-52","bounded-52","bounded-64","bounded_filter-52",
                     "combined-52","combined-64","combined_filter-52"):
            self.assertLess(stripes[key]["adjacent"]["mae"],.02)
            self.assertLess(chart[key]["leak"],.005)
            self.assertLess(abs(chart[key]["near_spread"]-chart[key]["ideal_spread"]),.01)
            self.assertEqual(chart[key]["reversals"],0)
        self.assertLess(abs(chart["filtered-52"]["energy"]-1),.05)
        self.assertEqual(chart["filtered-52"]["empty_fraction"],0)
        partly = read("texture")["partial"]
        self.assertGreater(partly["masked-52"]["adjacent"]["mae"],.1)
        for key in ("bounded-52","bounded-64","bounded_filter-52",
                     "combined-52","combined-64","combined_filter-52"):
            self.assertLess(partly[key]["adjacent"]["mae"],.02)
        for name in ("bounded_filter-52","combined_filter-52"):
            self.assertLess(abs(chart[name]["energy"]-1),.05)
            self.assertEqual(chart[name]["empty_fraction"],0)

    def test_subpixel_edges(self):
        phase = read("phase")
        self.assertEqual(len(set(phase["cache_x"])),33)
        records = phase["methods"]
        for ending in ("-52","-64","_filter-52"):
            self.assertLess(records["combined"+ending]["mean"],records["bounded"+ending]["mean"])
        self.assertLess(records["mixed-64"]["mean"],records["closest-64"]["mean"])
        for group in read("results")["cases"].values():
            for count in ("32","128"):
                m = group["methods"]
                for ending in ("-52","-64","_filter-52"):
                    self.assertLessEqual(m["combined"+ending][count]["boundary"],
                                         m["bounded"+ending][count]["boundary"]+.1)
                self.assertLessEqual(m["mixed-64"][count]["boundary"],m["closest-64"][count]["boundary"]+.1)

    def test_camera_samples_and_scale(self):
        references = read("references")
        for y in ROWS:
            for r in RADII:
                for count in (32,128):
                    v = references[tag(y,r,count)]
                    self.assertEqual((v["row"],v["radius"],v["samples"]),(y,r,count))
                    self.assertLess(v["projection_error_px"],.01)
                    self.assertEqual(len(v["view_ms"]),count)
        optics = read("diffraction")
        closeup = read("closeup")
        self.assertEqual(optics["geometry_sha256"],closeup["reference"]["hash"])
        expected = 2.44*.00055*32*(1+closeup["magnification"])*2048/36
        self.assertAlmostEqual(optics["airy_diameter_px"],expected)
        self.assertLess(optics["patches"]["32"]["gradient"],optics["patches"]["geometry"]["gradient"])

    def test_browser_pages_and_events(self):
        source,page = build.study()
        report = read("browser")
        self.assertEqual(set(report),set(CASES))
        for key,record in report.items():
            mode,taps = lens_key(key)
            html = page.replace(source,build.make(source,mode,32,taps))
            self.assertEqual(hashlib.sha256(html.encode()).hexdigest(),record["html"])
            self.assertTrue(record["complete"] and not record["lost"] and not record["error"])
            events = record["events"]
            self.assertEqual(events["r"][1],0)
            self.assertEqual(events["double"][1],0)
            self.assertEqual(events["sameRow"][0]>0,key not in ("off","original","prototype"))
            for e in ("tap","up","down"):
                self.assertEqual(events[e][0]>0,key!="off")
            if mode in ("filtered","mixed","closest","bounded_filter","combined_filter"):
                self.assertEqual(record["cache"],[1016,1008,True,3031,1704])


if __name__=="__main__":
    unittest.main()
