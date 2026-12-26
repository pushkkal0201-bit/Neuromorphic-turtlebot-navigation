import unittest
import numpy as np
import audit013 as a
import verify013 as v


class AuditTests(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(a.cluster([.20]*360),(0,0))
        self.assertEqual(a.cluster([.19]*360),(360,360))

    def test_seam(self):
        r = np.full(360,np.inf)
        r[[359,0,1,60]] = .18
        self.assertEqual(a.cluster(r),(4,3))

    def test_invalid(self):
        for r in ([.2]*359,[np.nan]*360,[-1]*360):
            with self.assertRaises(ValueError):
                a.cluster(r)

    def test_same_index(self):
        low = np.zeros((6,360),dtype=bool)
        low[:2,0] = True
        low[2:5,1] = True
        low[5,0] = True
        self.assertEqual(a.longest_streak(low),3)

    def test_thin_target(self):
        # A synthetic 2 mm radius disk centred on one ray at 18 cm.
        angles = a.n.h.b.ANGLES - a.n.h.b.ANGLES[90]
        perpendicular = .18*np.sin(angles)
        valid = (abs(perpendicular)<=.002) & (np.cos(angles)>0)
        r = np.full(360,np.inf)
        r[valid] = .18*np.cos(angles[valid])-np.sqrt(.002**2-perpendicular[valid]**2)
        self.assertEqual(a.cluster(r),(1,1))
        self.assertEqual(a.resample(r,0,1),(100,100))

    def test_redraw(self):
        r = np.full(360,.27)
        self.assertEqual(a.resample(r,0,2),(0,0))
        self.assertEqual(a.resample(r,3,5),a.resample(r,3,5))

    def test_pairing(self):
        rows = a.read(a.HERE/"reference/audit.csv")
        v.validate(rows)
        rows[1] = rows[0]
        with self.assertRaises(ValueError):
            v.validate(rows)

    def test_replay(self):
        c,b = next(a.n.cases())
        ref = a.read(a.n.HERE/"reference/trials.csv")[0]
        self.assertEqual(a.replay((c,b,ref))["outcome"],ref["outcome"])
