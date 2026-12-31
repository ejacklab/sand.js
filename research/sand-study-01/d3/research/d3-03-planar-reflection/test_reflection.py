"""Run with unittest from this folder. The tests use short synthetic counterexamples too."""
import ctypes as C
import json
from pathlib import Path
import unittest

import numpy as np

from optics import fresnel, trace, LEVEL
from resolve import HEADER, VERT, MODES
from terrain import (gl, init_gl, check_gl, program, handle, texture, pool_window,
                     FRAMEBUFFER, RGBA, RGBA32F, COLOR, TEXTURE, FLOAT)


class Physics(unittest.TestCase):
    def test_shader_vs_independent_angle_form(self):
        init_gl()
        shader = Path("water.glsl").read_text().split("vec3 reflectedLight")[0]
        program(VERT, HEADER + shader + """
        void main() {
            float c=(gl_FragCoord.x-.5)/1024.;
            color=vec4(dielectric(c));
        }""")
        gl.glBindFramebuffer(FRAMEBUFFER,handle(gl.glGenFramebuffers))
        tex = texture(0,RGBA32F,1025,1,RGBA,FLOAT)
        gl.glFramebufferTexture2D(FRAMEBUFFER,COLOR,TEXTURE,tex,0)
        gl.glViewport(0,0,1025,1)
        gl.glDrawArrays(4,0,3)
        data = np.empty((1025,4),np.float32)
        gl.glReadPixels(0,0,1025,1,RGBA,FLOAT,C.c_void_p(data.ctypes.data))
        check_gl()
        f = data[:,0]
        self.assertAlmostEqual(f[0],1,places=6)
        self.assertLess(abs(f[-1]-.02),.001)
        self.assertTrue(np.all(np.diff(f)<=1e-7))
        np.testing.assert_allclose(f,fresnel(np.arange(1025)/1024),rtol=0,atol=5e-7)

    def test_ray_miss_and_known_wall(self):
        top = np.full((12,12),LEVEL-1)
        origin = np.array([[(8.25-1152)*1.13,LEVEL,8.25*1.13-1700]])
        ray = np.array([[-.5,1.,-1.]])
        self.assertTrue(np.isinf(trace(top,origin,ray)[0]))
        # Bed height rises 2 units per unit of travel. Gap starts at 1 and closes at t=1.
        top[:] = (LEVEL-1+2*(8.25-np.arange(12))*1.13)[:,None]
        self.assertAlmostEqual(trace(top,origin,ray)[0],1,places=6)


class Evidence(unittest.TestCase):
    def test_published_comparisons(self):
        for pitch in (.25,.4,.65):
            with self.subTest(pitch=pitch):
                report = json.loads(Path(f"evidence/pitch-{pitch}.json").read_text())
                g,rows = report["geometry"],report["results"]
                self.assertEqual(set(rows),{"dry",*MODES})
                self.assertLessEqual(g["cpu_mismatches"],g["rays"]*.02)
                self.assertLessEqual(g["mirror_reprojection_max_px"],1)
                self.assertGreater(g["minimum_clearance"],0)
                self.assertGreater(g["exposed_damp_roi"]["count"],0)
                self.assertEqual(rows["legacy-off"]["hf"],0)
                self.assertGreater(rows["wet"]["shallow_hf"],0)
                for name,row in rows.items():
                    if name=="dry":
                        continue
                    base = "legacy-off" if name.startswith("legacy") else "wet"
                    self.assertEqual(row["outside_hash"],rows[base]["outside_hash"])
                    self.assertEqual(row["distant_changes"],0)
                    self.assertEqual(row["outside_water_in_crop"],0)
                self.assertLess(rows["guarded"]["smooth_mae"],rows["narrow"]["smooth_mae"])
                self.assertLess(rows["cropped"]["smooth_mae"],rows["mirror"]["smooth_mae"])
                win = report["draws"]["window"]
                self.assertEqual(pool_window(pitch),tuple(win[k] for k in ("left","bottom","width","height")))


if __name__=="__main__":
    unittest.main()
