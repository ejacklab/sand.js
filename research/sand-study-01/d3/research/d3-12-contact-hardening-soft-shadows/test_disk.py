"""Independent analytic and all-triangle checks of the finite-disk reference."""
import ctypes as C
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np


def brute(grid, cell, pixels, samples, elevation, azimuth, radius, lift):
    """Intersect each ray with every mesh triangle via Möller–Trumbore."""
    y, x = np.indices(grid.shape)
    vertices = np.stack([cell*x, cell*y, grid], axis=-1).reshape(-1, 3)
    w = grid.shape[1]
    p = (y*w+x)[:-1, :-1].reshape(-1, 1, 1)
    triangles = (p+np.array([[0, 1, w], [w, 1, w+1]])).reshape(-1, 3)
    a,b,c = vertices[triangles].transpose(1, 0, 2)
    e1, e2 = b-a, c-a
    t = np.arange(samples)+.5
    offsets = np.sqrt(t/samples)*np.tan(radius)*np.exp(1j*np.pi*(3-np.sqrt(5))*t)
    light = np.array([np.cos(elevation)*np.cos(azimuth),
                      np.cos(elevation)*np.sin(azimuth), np.sin(elevation)])
    right = np.array([-np.sin(azimuth), np.cos(azimuth), 0.])
    rays = light+offsets.real[:, None]*right+offsets.imag[:, None]*np.cross(light, right)
    cross = np.cross(rays[:, None, :], e2)
    det = (cross*e1).sum(-1)
    values = []
    for pixel in pixels:
        # Limit from above lets a ray intersect a face it enters immediately.
        d = vertices[pixel]+[0, 0, max(lift, 1e-9)]-a
        q = np.cross(d, e1)
        u = (cross*d).sum(-1)/det
        v = rays@q.T/det
        distance = (q*e2).sum(-1)/det
        hit = (u >= 0) & (v >= 0) & (u+v <= 1) & (distance > 0)
        values.append(1.-hit.any(axis=1).mean())
    return np.array(values, np.float32)


class Disk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            so = Path(folder)/'disk.so'
            subprocess.run(['g++', '-std=c++17', '-O3', '-fPIC', '-shared',
                            str(Path(__file__).with_name('disk.cpp')), '-o', str(so)], check=True)
            cls.disk = C.CDLL(str(so)).disk
            f = np.ctypeslib.ndpointer(dtype=np.float32, flags='C_CONTIGUOUS')
            i = np.ctypeslib.ndpointer(dtype=np.int32, flags='C_CONTIGUOUS')
            cls.disk.argtypes = [f, C.c_int, C.c_int, C.c_double, i, C.c_int,
                                 C.c_int, *([C.c_double]*4), f]
            cls.disk.restype = None

    def value(self, grid, cell, pixels, samples, elevation, azimuth, radius, lift):
        result = np.empty(len(pixels), np.float32)
        self.disk(np.ascontiguousarray(grid,np.float32), *grid.shape[::-1], cell,
                  np.asarray(pixels, np.int32), len(pixels), samples, elevation,
                  azimuth, radius, lift, result)
        return result

    def test_brute(self):
        grid = np.random.default_rng(83704216).normal(size=(6,7)).astype(np.float32)
        for angle in np.arange(8)*np.pi/4:
            for lift in (0.,.18):
                args = (grid,1.13,range(grid.size),128,.21,angle,.04,lift)
                np.testing.assert_array_equal(self.value(*args),brute(*args))

    def test_circle_segment(self):
        # A transverse ridge of height z at horizontal distance d blocks
        # rays whose tangent-plane up coordinate is below tan(atan(z/d)-E).
        w, e, radius = 50,.21,.028
        grid = np.zeros((9,w),np.float32)
        grid[:,44] = 8
        d = np.arange(31,46,dtype=float)
        d = d[d<=44]
        pixels = 4*w+44-d.astype(np.int32)
        t = np.clip(np.tan(np.arctan(8/d)-e)/np.tan(radius),-1.,1.)
        exact = (np.arccos(t)-t*np.sqrt(1-t*t))/np.pi
        actual = self.value(grid,1.,pixels,8192,e,0,radius,0.)
        np.testing.assert_allclose(actual,exact,atol=.002)
        self.assertTrue(np.all(np.diff(actual)>=0))

    def test_flat_edges_and_degenerate_sun(self):
        grid = np.zeros((4,4),np.float32)
        np.testing.assert_array_equal(self.value(grid,1.,range(16),64,.21,0,.02,0.),1)
        grid[0,-1] = 2
        np.testing.assert_array_equal(self.value(grid,1.,[0,3,12],1,.21,0,0,0),[0,1,1])
        np.testing.assert_array_equal(self.value(grid,1.,[12,3],1,.21,-np.pi/4,0,0),[0,1])
        self.assertTrue(np.isnan(self.value(grid,1.,[16],1,.21,0,0,0)).all())
        self.assertTrue(np.isnan(self.value(grid,1.,[0],1,.21,0,.25,0)).all())
