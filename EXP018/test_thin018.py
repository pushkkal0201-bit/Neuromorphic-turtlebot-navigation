import unittest
import numpy as np
import thin018 as b
from verify018 import compare, validate


class ThinTests(unittest.TestCase):
    def test_design(self):
        self.assertEqual(len({tuple(c.values()) for c in b.cases()}), 2592)

    def test_shared_noise(self):
        fast = b.scene("crossing", 10, 20, .15, 3, 7)
        slow = b.scene("crossing", 10, 5, .15, 3, 7)
        for x, y in zip(fast, slow):
            np.testing.assert_array_equal(x[::4], y)

    def test_clean(self):
        for path in ("radial", "crossing"):
            x, _, truth = b.scene(path, 20, 20, .15, 0, 2)
            self.assertFalse((x[~truth] < .20).any())
            self.assertTrue((x[truth] < .20).any())

    def test_between(self):
        _, _, truth = b.scene("radial", 4, 5, .6, 0, 0)
        self.assertFalse(truth.any())

    def test_width(self):
        x, t, _ = b.scene("radial", 4, 20, .02, 0, 1)
        out = b.detect(x, t)
        self.assertFalse(out["spatial"].any())
        self.assertTrue(out["connected"].any())

    def test_seam(self):
        x = np.full((2, 360), np.inf)
        x[0, [358, 359, 0, 1]] = .18
        out = b.detect(x, [0, .2])
        self.assertEqual(out["spatial_pair"].sum(), 4)
        self.assertFalse(out["consecutive"].any())

    def test_interrupted(self):
        x = np.full((3, 360), np.inf)
        x[[0, 2], 0] = .18
        out = b.detect(x, [0, .05, .10])
        self.assertFalse(out["spatial_pair"].any())
        self.assertTrue(out["connected"][2, 0])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            b.scene("radial", 4, 7, .15, 1, 0)

    def test_incomplete(self):
        block = list(b.evaluate(next(b.cases())))
        validate(block)
        with self.assertRaises(ValueError):
            validate(block[:-1])

    def test_changed(self):
        with self.assertRaises(ValueError):
            compare([{"hit": "0"}], [{"hit": 1}])
