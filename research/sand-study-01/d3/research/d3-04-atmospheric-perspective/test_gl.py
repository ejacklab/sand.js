"""Check the actual shader in linear light with the GLES replay libraries."""
import unittest

import numpy as np
from setup04 import HERE
import replay
from transport import DARK, BRIGHT, WIDTH, DIRECTIONS, grid, samples
from variants import LANDSCAPES, WEATHER, SINGLE, code


class Transport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gl = replay.start()
        grid(cls.gl)

    def test_vacuum_and_zero_distance(self):
        # Zero density selects clear, avoiding the undefined 0 / 0 source mixture.
        for name in LANDSCAPES:
            output = samples(self.gl,code("dunes",name))
            for im, p in zip(output,(DARK,BRIGHT)):
                self.assertLess(np.max(np.abs(im[:,0]-p)),1e-6,name)
                if name=="clear":
                    self.assertLess(np.max(np.abs(im-p)),1e-6)
            ratio = (output[1]-output[0])/(BRIGHT-DARK)
            self.assertGreaterEqual(ratio.min(),0.)
            self.assertLessEqual(ratio.max(),1.+2e-6)
            self.assertLessEqual(np.diff(ratio,axis=1).max(),2e-6,name)
            self.assertLess(np.max(np.abs(output[0][5]-output[0][6])),5e-5,name)

    def test_five_percent_and_patch_contrast(self):
        # Derive the target from the definition of meteorological optical range.
        for name in LANDSCAPES[3:]:
            distance = (WEATHER | SINGLE).get(name,(name,15000.))[1]
            dark, bright = samples(self.gl,code("dunes",name,eye_m=0.),step=distance/(WIDTH-1))
            T = (bright[0]-dark[0])/(BRIGHT-DARK)
            expected = .05**np.linspace(0.,1.,WIDTH)
            np.testing.assert_allclose(T[:,1],expected,atol=2e-6,rtol=0,err_msg=name)
            if name.startswith(("uniform","layer","angled")):
                self.assertLess(np.max(np.abs(T-expected[:,None])),2e-6)
            else:
                self.assertTrue(T[-1,0] > .05 > T[-1,2])

    def test_analytic_height_integral(self):
        distance = np.arange(WIDTH)*5.
        # Compare the closed form in B with independent composite quadrature.
        glsl = samples(self.gl,code("dunes","layer"))
        T = (glsl[1]-glsl[0])/(BRIGHT-DARK)
        for i, ray in enumerate(DIRECTIONS):
            fraction = (np.arange(128)+.5)/128
            h = 136.+ray[1]*distance[:,None]*fraction
            column = distance*np.mean(np.exp(-h/180.),axis=1)
            self.assertLess(np.max(np.abs(T[i,:,1]-.05**(column/15000.))),1e-5)

    def test_sun_azimuth(self):
        for name in ("uniform","layer","angled","one","directional","four"):
            dark,_ = samples(self.gl,code("dunes",name))
            toward,away = dark[1,600],dark[2,600]
            if name in ("layer","uniform"):
                np.testing.assert_allclose(toward,away,atol=1e-6)
            else:
                self.assertTrue(np.all(toward>away),name)


if __name__ == "__main__":
    unittest.main()
