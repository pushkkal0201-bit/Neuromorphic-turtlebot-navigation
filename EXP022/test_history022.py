import unittest
import numpy as np
import history022 as h
from verify022 import validate


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.c = dict(diameter_mm=6,hz=5,speed=.05,nearest_cm=19,noise_cm=0,phase=0)

    def test_design(self):
        self.assertEqual(len({tuple(c.values()) for c in h.cases()}),432)

    def test_clean_regression(self):
        blank, immediate, *_ = h.evaluate(self.c)
        self.assertEqual(blank["frames"],2)
        self.assertEqual(blank["adaptive_ms"],200)
        self.assertEqual(immediate["fixed_ms"],200)
        self.assertEqual(immediate["adaptive_ms"],"")

    def test_noisy_pair(self):
        c = dict(self.c,noise_cm=1)
        x,t,_ = h.scene(c,"blank")
        y,_,_ = h.scene(c,"gap_0")
        np.testing.assert_array_equal(x[t>=0],y[t>=0])

    def test_gap(self):
        for hz in (5,10,20):
            x,t,_ = h.scene(dict(self.c,hz=hz),"gap_600")
            self.assertEqual(np.isinf(x[t<0,0]).sum(),hz*3//5)

    def test_seam(self):
        x,t,_ = h.scene(self.c,"gap_0")
        self.assertTrue((x[t<0][:,[0,359]] == .23).all())
        self.assertTrue(np.isinf(x[t<0,90]).all())

    def test_missing(self):
        self.assertEqual(h.measure(np.ones((2,1),bool),np.zeros(2,bool),5),("",2))

    def test_zero(self):
        self.assertEqual(h.outcome(0,""),"lost")
        self.assertEqual(h.outcome("",0),"gained")
        self.assertEqual(h.outcome(0,50),"later")

    def test_invalid(self):
        with self.assertRaises(ValueError):
            h.scene(self.c,"bad")

    def test_broken_pair(self):
        block = list(h.evaluate(self.c))
        block[1]["fixed_ms"] = 0
        with self.assertRaises(ValueError):
            validate(block)

    def test_summary(self):
        overall = [r for r in h.summarize(list(h.evaluate(self.c))) if r["axis"]=="all"]
        self.assertEqual(overall[1]["lost_vs_blank"],1)

    def test_threshold_release_reproduces_unsupported_alarm(self):
        c = dict(self.c, diameter_mm=28, hz=10, speed=.18, phase=2)
        x,t,truth = h.scene(c,"blank")
        k = np.flatnonzero(truth)[-1] + 1
        self.assertTrue((x[k] >= h.io.LIMIT).all())
        self.assertTrue(h.a.detect(x,t,"adaptive")[k].any())
        self.assertFalse(h.a.detect(x,t,"motion_lif")[k].any())
