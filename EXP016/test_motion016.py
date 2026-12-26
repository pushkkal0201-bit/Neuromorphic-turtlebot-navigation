import unittest
import numpy as np
import motion016 as m
import verify016 as v


class MotionTests(unittest.TestCase):
    def test_ray(self):
        r = m.rays(np.array([.19]),np.array([0.]))
        self.assertAlmostEqual(r[0,0],.17)
        self.assertTrue(np.isinf(r[0,180]))

    def test_design(self):
        batch = list(m.cases())
        self.assertEqual(len(batch),720)
        self.assertEqual(len({c["seed"] for c in batch}),240)
        self.assertEqual(batch,list(m.cases()))

    def test_between_scans(self):
        x,y,_ = next(m.paths("crossing",1.6,0))
        self.assertGreater(np.min(np.hypot(x,y))-m.R,.2)
        self.assertLess(.19-m.R,.2)

    def test_return(self):
        x,y,windows = next(m.paths("intermittent",.15,4))
        inside = np.hypot(x,y)-m.R<.2
        self.assertTrue(all(inside[a:b].any() for a,b in windows))
        self.assertFalse(inside[20])

    def test_sectors(self):
        _,tracks = m.scene(dict(kind="multiple",speed=.45,phase=3,noise_cm=0,seed=1))
        self.assertEqual(len(tracks),2)
        self.assertFalse((tracks[0][1]&tracks[1][1]).any())

    def test_reproducible(self):
        c = list(m.cases())[2]
        self.assertEqual(list(m.evaluate(c)),list(m.evaluate(c)))

    def test_post_exit(self):
        hit = np.array([[0],[1],[1],[0],[1]],bool)
        truth = np.array([0,1,0,0,0],bool)
        row, = m.score(hit,[(truth,np.array([True]),[(0,5)])])
        self.assertEqual((row["delay_ms"],row["post_hits"],row["linger_ms"]),(0,2,200))

    def test_moving_ray(self):
        r = list(m.evaluate(dict(kind="crossing",speed=.45,phase=6,noise_cm=0,seed=1)))
        self.assertGreaterEqual(r[0]["frames"],2)
        self.assertEqual([i["hit"] for i in r],[1,0,0,0])

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            v.verify([])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            list(m.paths("missing",.45,5))
