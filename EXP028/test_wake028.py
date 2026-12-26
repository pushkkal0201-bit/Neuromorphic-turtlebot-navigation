import unittest
from wake028 import Brain, study, WAKE, latency


class WakeTests(unittest.TestCase):
    def test_boundary(self):
        b = Brain(True)
        self.assertGreater(latency(WAKE),91)
        self.assertEqual([b.step((d,)*3)[1] for d in (1.3,1.2,1.3,1.35)],[0,3,3,0])

    def test_bad_scan(self):
        for z in [(1,2),(1,2,-1),(1,float('nan'),2)]:
            with self.assertRaises(ValueError):
                Brain(True).step(z)

    def test_history(self):
        a,b = Brain(False),Brain(True)
        for z in [(2,.4,2)]*7+[(2,2,2)]*6+[(.4,2,2)]*7:
            self.assertEqual(a.step(z)[::2],b.step(z)[::2])

    def test_counts(self):
        rows = list(study())
        self.assertEqual([sum(x[i] for x in rows) for i in (3,4,5)],[2250,450,150])

    def test_sides(self):
        left = Brain(True).step((.37,2,2))[0]
        self.assertGreater(left[0],left[1])
        self.assertEqual(left[::-1],Brain(True).step((2,2,.37))[0])
