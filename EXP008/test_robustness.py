import unittest
import numpy as np
import robustness as r


class TestRobustness(unittest.TestCase):
    def test_splits(self):
        streams=set()
        for split,(_,n) in r.SPLITS.items():
            rows=list(r.cases(split))
            self.assertEqual(len(rows),18*n)
            self.assertEqual(rows,list(r.cases(split)))
            seeds={c["seed"] for c,b in rows}
            self.assertEqual(len(seeds),6*n)
            self.assertTrue(seeds.isdisjoint(streams))
            streams.update(seeds)

    def test_reflection(self):
        rows=list(r.cases("test"))
        for i in range(0,len(rows),6):
            self.assertEqual(rows[i+3][1],tuple((x,-y) for x,y in rows[i][1]))
            self.assertEqual([p[0]["noise_cm"] for p in rows[i:i+3]],list(r.NOISE))

    def test_margins(self):
        for sign in (-1,1):
            m=r.h.b.scan((0,0,0),((.8,0),(1.,sign)),0,np.zeros(360))
            a,b=r.margins(m)
            self.assertLess(sign*(a-b),-.1)

    def test_clear(self):
        msg=r.h.b.scan((0,0,0),(),0,np.zeros(360))
        self.assertEqual(r.margins(msg),(3.5,3.5))

    def test_gating(self):
        m=r.h.b.scan((0,0,0),((.8,0),),0,np.zeros(360))
        for mode in ("wide_start","path_gate"):
            self.assertEqual(r.width(mode,"ARM",m),7)
            self.assertEqual(r.width(mode,"PASS",m),3)
            m.ranges[120]=.54
            self.assertEqual(r.width(mode,"PASS",m),7)
            m.ranges[120]=np.inf

    def test_original_controller(self):
        c=dict(angle=30,radius_m=1.70,offset_deg=0.,seed=444)
        for mode in ("fixed3","fixed7","selective"):
            old=r.prior.simulate(c,mode)
            rng=np.random.default_rng(c["seed"])
            noise=rng.normal(0,.01,(127,360))
            boxes=((.8,0),r.polar(1.7,30))
            new,cmds=r.simulate(mode,boxes,lambda k,p:r.h.b.scan(p,boxes,k,noise[k]))
            self.assertEqual(cmds,[(row["linear"],row["angular"]) for row in old])
            self.assertEqual(new["inputs"],sum(row["inputs"] for row in old))
            self.assertEqual(new["motor"],sum(row["left_spikes"]+row["right_spikes"] for row in old))

    def test_pairing(self):
        c,boxes=next(r.cases("pilot"))
        rows=list(r.paired(c,boxes))
        self.assertEqual(len(rows),5)
        for row in rows:
            self.assertLessEqual(row["inputs"],7*row["active"])
            self.assertGreaterEqual(row["inputs"],3*row["active"])
            self.assertFalse(row["lost"] and row["gained"])
        self.assertTrue(rows[3]["same_commands"])

    def test_unknown(self):
        with self.assertRaises(ValueError):
            r.scene("bad",None)
