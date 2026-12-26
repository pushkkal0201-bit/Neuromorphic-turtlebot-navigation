import unittest
import numpy as np
import generalize as g


class GeneralizationTests(unittest.TestCase):
    def test_design(self):
        cases=list(g.cases())
        self.assertEqual(len(cases),192)
        self.assertEqual(cases,list(g.cases()))
        self.assertEqual(len(set(b for c,b in cases)),64)
        self.assertEqual(len(set(c["seed"] for c,b in cases)),64)

    def test_new_cases(self):
        previous={b for split in g.prev.SPLITS for c,b in g.prev.cases(split)}
        self.assertFalse(previous.intersection(b for c,b in g.cases()))

    def test_mirrors(self):
        cases=list(g.cases())
        for i in range(0,len(cases),6):
            c,b=cases[i]
            self.assertEqual(tuple((x,-y) for x,y in b),cases[i+3][1])
            self.assertEqual([v["noise_cm"] for v,_ in cases[i:i+3]],[0,1,3])

    def test_arming(self):
        for c,b in g.cases():
            noise=np.random.default_rng(c["seed"]).normal(0,c["noise_cm"]/100,360)
            msg=g.h.b.scan((0,0,0),b,0,noise)
            self.assertIn(g.h.choose(g.h.g.sectors(msg)[0])["turn"],("LEFT","RIGHT"))

    def test_corridor_replay(self):
        rows=g.audit()
        self.assertEqual(len(rows),10)
        for r in rows[1::2]:
            self.assertEqual(r["blocked_by"],"heading")
            self.assertGreaterEqual(r["end_front"],.8)
            self.assertLess(abs(r["end_yaw"]),.65)
            self.assertFalse(r["flipped"])

    def test_original_match(self):
        c,b=next(g.cases())
        ref=list(g.prev.paired(c,b))
        for r in g.evaluate(c,b):
            expected=next(x for x in ref if x["mode"]==r["mode"])
            for k in ("outcome","gap_cm","initial","motor","inputs","seconds"):
                self.assertEqual(r[k],expected[k])

    def test_bad_family(self):
        with self.assertRaises(ValueError):
            g.geometry("other",None)
