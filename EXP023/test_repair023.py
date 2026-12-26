import unittest
import numpy as np
import repair023 as r
from verify023 import validate


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.case = dict(diameter_mm=6, hz=5, speed=.05, nearest_cm=19, noise_cm=0, phase=0)

    def test_original(self):
        for hz in (5,10,20):
            x,t,_,_ = r.a.s.scene("staggered", 1, hz, "both", 25)
            out = r.detect(x,t)
            for key, method in (("fixed","motion_lif"),("adaptive","adaptive")):
                np.testing.assert_array_equal(out[key], r.a.detect(x,t,method))

    def test_unsupported_regression(self):
        c = dict(self.case, diameter_mm=28, hz=10, speed=.18, phase=2)
        x,t,truth = r.h.scene(c,"blank")
        out = r.detect(x,t)
        self.assertTrue((out["adaptive"] & (x>=.2)).any())
        for key in r.METHODS[2:]:
            self.assertFalse((out[key] & (x>=.2)).any())

    def test_recovered(self):
        x,t,truth = r.h.scene(self.case,"gap_0")
        out = r.detect(x,t)
        self.assertFalse(out["adaptive"][truth].any())
        self.assertTrue(out["approach"][truth].any())

    def test_faster_decay(self):
        x = np.full((12,360),np.inf)
        x[:10,:4] = .23
        x[-1,:4] = .19
        out = r.detect(x,np.arange(12)*.2)
        self.assertFalse(out["gated"][-1].any())
        self.assertTrue(out["fast"][-1].any())

    def test_seam(self):
        x = np.full((6,360),np.inf)
        x[:,[358,359,0,1]] = .23
        x[-1,[358,359,0,1]] = .19
        out = r.detect(x,np.arange(6)*.2)
        self.assertEqual(out["approach"][-1].sum(),4)
        self.assertFalse(out["fast"][-1].any())

    def test_causality(self):
        x,t,_ = r.h.scene(self.case,"gap_0")
        short = r.detect(x[:12], t[:12])
        for key, mask in r.detect(x,t).items():
            np.testing.assert_array_equal(short[key], mask[:12])

    def test_boundary(self):
        for mask in r.detect(np.full((4,360),.20),np.arange(4)*.1).values():
            self.assertFalse(mask.any())

    def test_bad_time(self):
        with self.assertRaises(ValueError):
            r.detect(np.full((3,360),.2),[0,.1,.3])

    def test_missing(self):
        with self.assertRaises(ValueError):
            validate([])

    def test_counts(self):
        rows = list(r.evaluate("022",0,self.case,"gap_0"))
        summary = list(r.summarize(rows))
        self.assertEqual(summary[-1]["gained_old"],1)
