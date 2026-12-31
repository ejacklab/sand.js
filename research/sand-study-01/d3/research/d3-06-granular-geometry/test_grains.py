"""Fast checks for the algorithms, authored records and SRR-controlled inputs."""
import json
from pathlib import Path
import subprocess
import unittest

import numpy as np

import run
import variants
from connectivity import patches
import lod
import reference
from capture import sha

DATA = Path(__file__).parent/"evidence"
ALL = run.FIRST + ("mixed", "partial", "combined", "indexed")


def record(name):
    return json.loads((DATA/(name+".json")).read_text())


class Algorithms(unittest.TestCase):
    def test_frozen(self):
        source, page = run.study()
        self.assertEqual(run.script_for("original", run.SEEDS[0]), source)
        self.assertEqual(page.count(source), 1)
        for name in ALL:
            with self.subTest(name=name):
                code = run.script_for(name, run.SEEDS[0])
                self.assertEqual(code.split("function render(){")[1], source.split("function render(){")[1])
                self.assertEqual(code.split(variants.CHIPS)[1], source.split(variants.CHIPS)[1])
                subprocess.run(["node", "--check"], input=code, text=True, check=True)

    def test_guarded(self):
        source = run.study()[0]
        for name, anchor in [("shape", variants.HEIGHT), ("probe", variants.HEIGHT),
                             ("sort", variants.LOOP), ("space", variants.DRAW),
                             ("mixed", variants.GRAIN), ("combined", variants.CHIPS)]:
            for count in (0, 2):
                with self.assertRaises(ValueError):
                    variants.apply(source.replace(anchor, anchor*count), name)

    def test_triangle(self):
        grid = np.array([[1., 3.], [5., 12.]])
        # Two points either side of the tile's shared diagonal.
        self.assertAlmostEqual(lod.interpolate(grid, .25, .25), 2.5)
        self.assertAlmostEqual(lod.interpolate(grid, .75, .75), 8.)
        self.assertAlmostEqual(lod.interpolate(grid, .5, .5), 4.)

    def test_connectivity(self):
        # Owners 1 and 2 occupy opposite diagonals. Only owner 2 is joined.
        # Owner 3 is a chain, 4 is split, 5 a singleton, 6 a shell chip.
        labels = np.array([[1, 2, 0, 3, 3, 4, 0, 4],
                           [2, 1, 0, 3, 0, 5, 6, 6]], np.uint32)
        self.assertEqual(patches(labels, 5), dict(connected=2, fragmented=2))

    def test_gradients(self):
        reference.check()

    def test_shadow_interactions(self):
        for suffix in ["pbr", "focus", "shadow", "scatter"]:
            source = run.script_for("original-"+suffix, run.SEEDS[0])
            self.assertNotEqual(source, run.study()[0])
            self.assertEqual(variants.mixed(source), run.script_for("mixed-"+suffix, run.SEEDS[0]))


class Evidence(unittest.TestCase):
    def test_surface_isolation(self):
        data = record("surfaces")
        self.assertEqual(len(data), len(ALL)*len(run.SEEDS))
        for seed in run.SEEDS:
            def row(name):
                return data[f"{name}_{seed}"]
            base = row("original")
            for name in ALL:
                for field in ["marks_sha", "chips_sha", "bed_sha", "seed", "diameter_cells", "aspect"]:
                    self.assertEqual(row(name)[field], base[field])
                self.assertGreater(row(name)["exposed"], .9*base["exposed"])
            for name in ("shape","mixed","probe"):
                self.assertEqual(row(name)["center_sha"], base["center_sha"])
            for name in ("space", "combined"):
                self.assertLess(row(name)["close_fraction"], .8*base["close_fraction"])
            self.assertEqual(row("space")["center_sha"], row("combined")["center_sha"])
            for name in ("sort", "partial", "indexed"):
                self.assertGreater(row(name)["neighbor_corr"], base["neighbor_corr"]+.02)
                self.assertEqual(row(name)["count_excess"], base["count_excess"])

    def test_patch_counts(self):
        surfaces, patches_by_job = record("surfaces"), record("connectivity")
        self.assertEqual(patches_by_job.keys(), surfaces.keys())
        for job, row in surfaces.items():
            self.assertEqual(sum(patches_by_job[job].values()), row["exposed"] - row["singletons"])
        for seed in run.SEEDS:
            self.assertGreater(patches_by_job[f"space_{seed}"]["connected"],
                               patches_by_job[f"original_{seed}"]["connected"])

    def test_orientation_gate(self):
        data = record("selection")
        for seed in run.SEEDS:
            full, partial, indexed = (data[f"{n}_{seed}"] for n in ("sort", "partial", "indexed"))
            self.assertEqual(partial["below"], partial["count"])
            self.assertEqual(partial["count"], full["below"])
            self.assertAlmostEqual(indexed["fraction"], .6, delta=.01)
            self.assertAlmostEqual(indexed["count"]/full["count"], .6, delta=.01)

    def test_profiles(self):
        data = record("profiles")
        self.assertEqual(data["probe"]["unique"], 1)
        self.assertGreater(data["shape"]["unique"], data["mixed"]["unique"])
        self.assertTrue(0 < data["mixed"]["unchanged"] < 512)

    def test_timing_hashes(self):
        data = record("surfaces")
        timing = record("timing")
        for name in ALL:
            repeats = [r for r in timing["runs"] if r["name"]==name and r["scale"]==1]
            self.assertEqual(len(repeats), 5)
            for r in repeats:
                for key in ("top_sha", "tint_sha"):
                    self.assertEqual(r[key], data[name+"_83704216"][key])
            self.assertEqual({r["scale"] for r in timing["runs"] if r["name"]==name}, {.5,1,1.5})

    def test_views(self):
        frames = record("frames")
        for name in ALL:
            for seed in run.SEEDS:
                row = frames[f"{name}_{seed}"]
                self.assertEqual(row["script"], sha(run.script_for(name,seed).encode()))
                self.assertEqual(set(row["frames"]), {"study","near","mid","far"})
                for key, view in row["frames"].items():
                    ref = frames[f"original_{seed}"]["frames"][key]
                    for field in ("eye", "focus"):
                        self.assertEqual(view[field], ref[field])
                    self.assertEqual(view["center_clip_pct"], 0)
        self.assertEqual(record("local")["native1"]["sha256"],
                         frames["original_83704216"]["sha256"]["near.png"])
        for effect, check in record("interactions").items():
            for geom in ("original", "mixed"):
                actual = sha(run.script_for(geom+"-"+effect,run.SEEDS[0]).encode())
                self.assertEqual(check["rows"][geom]["script"], actual)
        self.assertEqual(len(record("interactions")), 4)


if __name__ == "__main__":
    unittest.main()
