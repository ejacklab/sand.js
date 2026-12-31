"""Check the sky integrator against exact planes and brute-force triangles."""
import ctypes
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np


def brute(grid, cell, pixel, radius, samples):
    """Möller–Trumbore intersection of every ray with every triangle."""
    y, x = np.indices(grid.shape)
    vertices = np.stack((x*cell, y*cell, grid), axis=-1).reshape(-1, 3)
    w = grid.shape[1]
    corners = (y*w+x)[:-1, :-1].ravel()
    triples = corners[:, None, None]+np.array([[0, 1, w], [1, w+1, w]])
    a, b, c = vertices[triples.reshape(-1, 3)].transpose(1, 0, 2)
    e1, e2 = b-a, c-a
    # A tiny vertical lift catches rays entering the solid immediately.
    origin = vertices[pixel]+[0., 0., 1.e-8]-a
    i = np.arange(samples)+.5
    phi = np.pi*(3-np.sqrt(5))*i
    rays = np.stack((np.cos(phi), np.sin(phi), np.sqrt(samples/i-1)), axis=1)
    cross = np.cross(rays[:, None, :], e2)
    det = (cross*e1).sum(-1)
    u = (cross*origin).sum(-1)/det
    q = np.cross(origin, e1)
    v = (rays@q.T)/det
    distance = (q*e2).sum(-1)/det
    hit = (u >= 0) & (v >= 0) & (u+v <= 1) & (distance > 0) & (distance <= radius*cell)
    return 1-hit.any(axis=1).mean()


class SkyVisibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            so = Path(folder)/'reference.so'
            source = Path(__file__).with_name('reference.cpp')
            subprocess.run(['g++', '-std=c++17', '-O3', '-shared', '-fPIC',
                            str(source), '-o', str(so)], check=True)
            cls.visibility = ctypes.CDLL(str(so)).visibility
            f = np.ctypeslib.ndpointer(dtype=np.float32, flags='C_CONTIGUOUS')
            i = np.ctypeslib.ndpointer(dtype=np.int32, flags='C_CONTIGUOUS')
            cls.visibility.argtypes = [f, ctypes.c_int, ctypes.c_int, ctypes.c_float, i,
                                       ctypes.c_int, ctypes.c_int, ctypes.c_float, f]
            cls.visibility.restype = None

    def sky(self, grid, cell, pixels, radius, samples):
        result = np.empty(len(pixels), np.float32)
        self.visibility(np.ascontiguousarray(grid, np.float32), *grid.shape[::-1], cell,
                        np.asarray(pixels, np.int32), len(pixels), samples, radius, result)
        return result

    def test_planes(self):
        y, x = np.indices((7, 7))
        for a, b in ((0, 0), (1, 0), (0, -1), (1, -1), (1, 2)):
            # Projected area common to world-up and tilted hemispheres.
            expected = .5*(1+1/np.sqrt(1+a*a+b*b))
            actual = self.sky(2*(a*x+b*y), 2, [24], 4, 16384)[0]
            self.assertAlmostEqual(actual, expected, delta=.002)
        np.testing.assert_array_equal(self.sky(x*0, 1, range(49), 8, 256), 1.)

    def test_cutoff_and_open_border(self):
        grid = np.random.default_rng(9).normal(size=(5, 6)).astype(np.float32)
        for radius in (.4, 2.25, 10):
            actual = self.sky(grid, 1.125, range(grid.size), radius, 256)
            expected = [brute(grid, 1.125, p, radius, 256) for p in range(grid.size)]
            np.testing.assert_array_equal(actual, expected)
