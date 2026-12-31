"""Fast checks for the independent numerical model and variant boundaries."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiment import study
from modules import d3_01_volumetric
import transport
import variants


class DustTests(unittest.TestCase):
    def test_column(self):
        for start in (-40., 0., 13., 49., 50.):
            y = np.linspace(start, 50, 4097)
            numerical = np.trapezoid(1-transport.smooth(y/50), y)
            self.assertAlmostEqual(transport.column(start), numerical, places=5)

    def test_clear(self):
        for mode in ("probe", "A", "B", "C", "BC"):
            t, scatter, _ = transport.integrate(mode, 0, 8)
            self.assertEqual(t, 1.)
            np.testing.assert_array_equal(scatter, 0.)

    def test_shadow(self):
        y = np.linspace(-40, 50, 128)
        expected = transport.visibility(y, "dense")
        self.assertLess(expected.min(), .01)
        self.assertGreater(expected.max(), .99)
        np.testing.assert_allclose(transport.visibility(y, "B"), expected, atol=1e-10)

    def test_convergence(self):
        for amount in (.25, 1.):
            rows = transport.compare(amount)
            self.assertLess(rows["dense"]["scatter_mae"], 1e-7)
            self.assertLess(rows["BC16"]["scatter_mae"], rows["B16"]["scatter_mae"])
            self.assertLess(rows["B16"]["jump"], rows["B"]["jump"])

    def test_isolation(self):
        source, _ = study()
        probe = d3_01_volumetric.apply(source, 1.)
        for mode in "ABC":
            code = variants.apply(source, 1., mode)
            self.assertNotEqual(code, probe)
            self.assertEqual("halfRise" in code, mode == "A")
            self.assertEqual("dustHorizon" in code, mode == "B")
            self.assertEqual("float beam=" in code, mode == "C")
            self.assertEqual(code.split("gl_FragColor=vec4(sqrt")[1],
                             source.split("gl_FragColor=vec4(sqrt")[1].replace(
                                 "sand.material.dispose();",
                                 ("sand.material.uniforms.dustHorizon.value.dispose();\n  "
                                  if mode == "B" else "") + "sand.material.dispose();"))
        with self.assertRaises(ValueError):
            variants.apply(source.replace("varying vec3 toEye;", ""), 1., "B")


if __name__ == "__main__":
    unittest.main()
