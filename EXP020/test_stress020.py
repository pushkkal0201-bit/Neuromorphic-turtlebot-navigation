import unittest
import numpy as np
import stress020 as s
from verify020 import validate


class StressTests(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(len({tuple(c.values()) for c in s.cases()}), 1728)

    def test_geometry(self):
        r = s.ranges(.19, 0, .01, np.array([1, -1]), np.zeros(2))
        self.assertAlmostEqual(r[0, 0], .18)
        self.assertTrue(np.isinf(r[0, 1]))

    def test_wrong_target(self):
        truth = np.array([[True, False], [False, False]])
        mask = np.array([[False, True], [False, True]])
        owner = np.array([[0, 1], [0, 1]])
        r = s.score(mask, np.array([0, .1]), truth, owner)
        self.assertEqual((r["hits"], r["false"]), (0, 1))

    def test_simultaneous(self):
        truth = np.ones((2, 2), bool)
        owner = np.array([[0, 1], [0, 1]])
        r = s.score(np.eye(2, dtype=bool), np.array([0, .1]), truth, owner)
        self.assertEqual((r["hits"], r["delays"]), (2, "0|100"))

    def test_invisible(self):
        r = s.score(np.zeros((1, 1), bool), [0], np.array([[True], [False]]),
                    np.array([[-1]]))
        self.assertEqual((r["targets"], r["sampled"], r["visible"], r["hits"]), (2, 1, 0, 0))

    def test_rates(self):
        fast = s.scene("staggered", 1, 20, "both", 11)
        slow = s.scene("staggered", 1, 5, "both", 11)
        for i, (x, y) in enumerate(zip(fast, slow)):
            np.testing.assert_array_equal(x[:, ::4] if i == 2 else x[::4], y)

    def test_drops(self):
        a = s.scene("single", 1, 10, "noise", 1)[0]
        b, _, _, owner = s.scene("single", 1, 10, "both", 1)
        self.assertTrue((np.isfinite(a) & np.isinf(b)).any())
        np.testing.assert_array_equal(owner == -1, np.isinf(b))
        np.testing.assert_array_equal(a[np.isfinite(b)], b[np.isfinite(b)])

    def test_clutter(self):
        a = s.scene("simultaneous", 0, 20, "clean", 1)
        b = s.scene("simultaneous", 1, 20, "clean", 1)
        np.testing.assert_array_equal(a[2], b[2])
        self.assertTrue((b[0] < a[0]).any())
        self.assertTrue((b[0][b[3] >= 2] > .20).all())

    def test_invalid(self):
        with self.assertRaises(ValueError):
            s.scene("single", 1, 10, "unknown", 0)

    def test_duplicate(self):
        block = list(s.evaluate(next(s.cases())))
        validate(block)
        with self.assertRaises(ValueError):
            validate(block[:-1] + [block[0]])
