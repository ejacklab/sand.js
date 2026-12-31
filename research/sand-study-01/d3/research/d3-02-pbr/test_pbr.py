"""Offline checks for experimental isolation, controls and reproducible evidence."""
import json
import math
import statistics
import unittest

import numpy as np

from archive import HERE, digest, recover
from experiment import study
from measure import compare, increments
from models import CONTROLS, ENTRY, MODELS, ORIGINAL, apply

DATA = HERE/"evidence"


class TestStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((DATA/"frames.json").read_text())
        cls.rows = cls.report["results"]
        cls.source, _ = study()

    def test_scope(self):
        self.assertEqual(set(self.rows), {*CONTROLS, *MODELS})
        self.assertEqual(list(self.report["variants"]),
                         json.loads((DATA/"waves.json").read_text())[-1]["models"])
        self.assertEqual(self.rows["baseline"]["published_different"], 0)
        self.assertEqual(self.report["environment"]["hashes"]["PROTOCOL.md"],
                         digest((HERE/"PROTOCOL.md").read_bytes()))
        before, tail = self.source.split(ENTRY)
        middle, after = tail.split(ORIGINAL)
        for name, row in self.rows.items():
            with self.subTest(name=name):
                script = apply(self.source, name)
                self.assertTrue(script.startswith(before))
                self.assertIn(ENTRY+middle, script)
                self.assertTrue(script.endswith(after))
                self.assertEqual(digest(script.encode()), row["js_sha"])
                self.assertEqual(script == self.source, name == "baseline")
        self.assertEqual(len({r["js_sha"] for r in self.rows.values()}), len(self.rows))

    def test_fail_closed(self):
        for name in MODELS:
            for anchor in [ENTRY, ORIGINAL]:
                for text in [self.source.replace(anchor, ""), self.source+anchor]:
                    with self.subTest(name=name, anchor=anchor[:12]), self.assertRaises(ValueError):
                        apply(text, name)

    def test_boundary_counts(self):
        old = np.full((7, 3), 3, dtype=np.uint8)
        new = np.repeat(np.array([[2], [3], [4], [5], [18], [19], [20]], dtype=np.uint8), 3, 1)
        diff = increments(new, old)
        np.testing.assert_array_equal(diff, [-10000, 0, 10000, 20000, 150000, 160000, 170000])
        self.assertEqual(int((diff >= 20000).sum()), 4)
        self.assertEqual(int((diff >= 160000).sum()), 2)

    def test_saved_pixels(self):
        frames = recover(DATA)
        name, original = next(frames)
        self.assertEqual(name, "baseline")
        name, dark = next(frames)
        self.assertEqual(name, "off")

        def audit(name, rgb):
            row = self.rows[name]
            self.assertEqual(rgb.shape, (1152, 2048, 3))
            for field, value in compare(rgb, original, dark if name != "off" else None).items():
                self.assertEqual(value, row[field], (name, field))
            # Independent fixed-point Y counts and region checks.
            r, g, b = rgb.astype(np.int32).transpose(2, 0, 1)
            y = 2126*r + 7152*g + 722*b
            self.assertAlmostEqual(y[350:400, 515:770].mean()/10000, row["hollow_mean"], delta=.001)
            self.assertAlmostEqual(y[245:285, 515:770].mean()/10000, row["rim_mean"], delta=.001)
            if name != "off":
                patch = dark[230:460, 200:1700].astype(np.int32)
                inc = y[230:460, 200:1700] - np.einsum("ijk,k->ij", patch, [2126,7152,722])
                for limit, field in [(2, "spread"), (16, "points")]:
                    self.assertEqual(np.count_nonzero(inc >= limit*10000), row[field])

        audit("baseline", original)
        audit("off", dark)
        for name, rgb in frames:
            with self.subTest(name=name):
                audit(name, rgb)

    def test_timing(self):
        bench = json.loads((DATA/"timing.json").read_text())
        self.assertEqual(set(bench["order"]), set(self.rows))
        for name, result in bench["results"].items():
            self.assertEqual(self.rows[name]["scene"], bench["scene"])
            ms = result["ms"]
            self.assertEqual(len(ms), bench["rounds"])
            self.assertGreaterEqual(len(ms), 5)
            self.assertGreater(min(ms), 0)
            self.assertEqual(statistics.median(ms), result["median"])
            self.assertEqual(sorted(ms)[math.ceil(.95*len(ms))-1], result["p95"])

    def test_physics_controls(self):
        data = json.loads((DATA/"optics.json").read_text())
        old = data["results"]["baseline"]
        self.assertAlmostEqual(old["integral"][0], 4*math.pi*5.8*(1-2**-59)/59, delta=.001)
        self.assertGreater(old["back_light"], 0)
        self.assertGreater(old["max_reciprocity_error"], .1)
        self.assertAlmostEqual(data["fresnel"][0], ((1.54424-1)/(1.54424+1))**2, places=6)
        self.assertAlmostEqual(data["fresnel"][1], 1., places=6)
        for name in MODELS:
            row = data["results"][name]
            self.assertEqual(row["back_light"], 0.)
            self.assertEqual(row["back_view"], 0.)
            self.assertLess(row["max_reciprocity_error"], .001)
            self.assertLessEqual(row["max_grid_delta"], .005)
            self.assertTrue(all(0 < v <= 1.005 for v in row["integral"]))


if __name__ == "__main__":
    unittest.main()
