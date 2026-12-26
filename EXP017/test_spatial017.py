import unittest
import numpy as np
import spatial017 as s
from verify017 import check


def scan(*frames):
    x = np.full((len(frames), 360), np.inf)
    for i, beams in enumerate(frames):
        x[i, list(beams)] = .18
    return s.detect(x, np.arange(len(x)) * .2)


class SpatialTests(unittest.TestCase):
    def test_seam(self):
        for name in ("spatial", "connected", "combined"):
            self.assertEqual(scan([358, 359, 0, 1])[name].sum(), 4)

    def test_three_insufficient(self):
        self.assertFalse(scan([0, 1, 2])["spatial"].any())
        self.assertFalse(scan([0, 1, 2])["connected"].any())

    def test_missing_center(self):
        for mask in scan([357, 358, 359, 1, 2, 3]).values():
            self.assertFalse(mask[0, 0])

    def test_thin(self):
        out = scan([90], [90], [90])
        self.assertFalse(out["spatial"].any())
        for name in ("lif", "connected", "combined"):
            self.assertEqual(out[name][:, 90].tolist(), [False, True, False])

    def test_motion(self):
        out = scan(range(10, 14), range(20, 24))
        self.assertFalse(out["lif"].any())
        self.assertTrue(out["connected"].any(axis=1).all())

    def test_subthreshold_memory(self):
        out = scan([1, 2, 3], [], [1])
        self.assertTrue(out["connected"][2, 1])
        self.assertFalse(out["combined"][2, 1])

    def test_threshold(self):
        for mask in s.detect(np.full((2, 360), .20), [0, .2]).values():
            self.assertFalse(mask.any())

    def test_invalid(self):
        for x in (np.full((1, 180), .18), np.full((1, 360), np.nan)):
            with self.assertRaises(ValueError):
                s.detect(x, [0])

    def test_causal(self):
        a = scan([1], [1, 2])
        b = scan([1], [1, 2], range(360))
        for key in a:
            np.testing.assert_array_equal(a[key], b[key][:2])

    def test_bad_record(self):
        for data in ([], [{"hit": "0"}]):
            with self.assertRaises(ValueError):
                check(data, [{"hit": 1}], "test")
