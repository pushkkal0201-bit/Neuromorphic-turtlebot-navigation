import unittest
import numpy as np
import adaptive021 as a
from verify021 import validate


class AdaptiveTests(unittest.TestCase):
    def test_fresh(self):
        self.assertEqual({c["seed"] for c in a.cases()}, set(range(24,48)))

    def test_threshold(self):
        result = a.threshold(np.array([.349, .35, .9]), np.array([.18, .18, .179]))
        np.testing.assert_array_equal(result, [1.6, 2.05, 1.6])

    def test_past_only(self):
        x = np.full((3,360), np.inf)
        x[:, :4] = .19
        x[2, :4] = .21
        first = a.detect(x[:2], [0,.2], "adaptive")
        np.testing.assert_array_equal(first, a.detect(x, [0,.2,.4], "adaptive")[:2])
        self.assertEqual(first[0].sum(), 4)

    def test_boundary_history(self):
        x = np.full((2,360), np.inf)
        x[0, :4] = .22
        x[1, :4] = .19
        self.assertEqual(a.detect(x, [0,.2], "adaptive").sum(), 0)
        self.assertEqual(a.detect(x, [0,.2], "motion_lif").sum(), 4)
        x[1, :4] = .17
        self.assertEqual(a.detect(x, [0,.2], "adaptive").sum(), 4)

    def test_decay(self):
        x = np.full((5,360), np.inf)
        x[0, :4] = .22
        x[-1, :4] = .19
        self.assertEqual(a.detect(x, np.arange(5)*.2, "adaptive").sum(), 4)

    def test_seam(self):
        x = np.full((2,360), np.inf)
        x[0,359] = x[1,1] = .17
        self.assertTrue(a.detect(x, [0,.1], "adaptive")[1,1])

    def test_control(self):
        for rate in (5,10,20):
            x,t,_,_ = a.s.scene("simultaneous",1,rate,"both",24)
            np.testing.assert_array_equal(a.detect(x,t,"control"), a.detect(x,t,"motion_lif"))

    def test_no_ghost(self):
        x,t,_,_ = a.s.scene("staggered",1,20,"noise",35)
        self.assertFalse((a.detect(x,t,"adaptive") & (x >= .20)).any())

    def test_invalid(self):
        with self.assertRaises(ValueError):
            a.detect(np.full((3,360), .19), [0,.1,.3], "adaptive")

    def test_bad_id(self):
        block = list(a.evaluate(next(a.cases())))
        validate(block)
        block[0]["hit_ids"] = "2"
        with self.assertRaises(ValueError):
            validate(block)
