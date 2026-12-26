import unittest
import numpy as np
import motion019 as m
from verify019 import validate


def scan(*beams, dt=.2):
    x = np.full((len(beams), 360), np.inf)
    for k, j in enumerate(beams):
        if j is not None:
            x[k, j] = .18
    return {name: m.detect(x, np.arange(len(x))*dt, name) for name in m.METHODS}


class MotionTests(unittest.TestCase):
    def test_moving(self):
        out = scan(0, 12)
        self.assertFalse(out["connected"].any())
        self.assertTrue(out["motion_lif"][1, 12])
        self.assertTrue(out["motion_pair"][1, 12])

    def test_wrap_both_directions(self):
        for a, b in ((359, 1), (1, 359)):
            self.assertTrue(scan(a, b)["motion_lif"][1, b])

    def test_rate_limits(self):
        for dt, radius in ((.2, 12), (.1, 6), (.05, 3)):
            for name in ("motion_lif", "motion_pair"):
                self.assertTrue(scan(0, radius, dt=dt)[name].any())
                self.assertFalse(scan(0, radius+1, dt=dt)[name].any())

    def test_silence(self):
        for mask in scan(0, None, 1).values():
            self.assertFalse(mask.any())

    def test_reset(self):
        self.assertEqual(scan(0, 1, 2)["motion_lif"].sum(), 1)

    def test_no_future(self):
        a, b = scan(1, 2), scan(1, 2, 3)
        for name in a:
            np.testing.assert_array_equal(a[name], b[name][:2])

    def test_no_ghost(self):
        x, t, _ = m.b.scene("crossing", 10, 20, .02, 3, 8)
        for method in m.METHODS:
            self.assertFalse((m.detect(x, t, method) & (x >= .2)).any())

    def test_invalid(self):
        for t in ([0, .1, .3], [0, 0, .1]):
            with self.assertRaises(ValueError):
                m.detect(np.full((3, 360), .18), t, "motion_lif")
        with self.assertRaises(ValueError):
            m.detect(np.full((2, 360), .18), [0, .2], "oops")

    def test_original_masks(self):
        for hz in (5, 10, 20):
            x, t, _ = m.b.scene("radial", 20, hz, .15, 3, 2)
            original = m.b.detect(x, t)
            for method in m.METHODS[:3]:
                np.testing.assert_array_equal(m.detect(x, t, method), original[method])

    def test_pairing(self):
        block = list(m.evaluate(next(m.b.cases())))
        validate(block)
        with self.assertRaises(ValueError):
            validate(block[:-1])
