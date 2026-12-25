import unittest
import numpy as np
import coverage_study as s


class StudyTests(unittest.TestCase):
    def test_layouts(self):
        cases = list(s.layouts())
        self.assertEqual(cases,list(s.layouts()))
        self.assertEqual(len(set(x[-1] for x in cases)),240)
        for a,b in zip(cases[::2],cases[1::2]):
            x,y = a[4][1]
            self.assertEqual(b[4][1],(x,-y))

    def test_original_sectors_and_turns(self):
        for *_,boxes,seed in s.layouts():
            msg = s.b.scan(s.b.START,boxes,0,np.random.default_rng(seed).normal(0,.01,360))
            front,left,right = s.sample(msg,3)
            self.assertEqual((left,front,right), s.b.sectors(msg))
            old = s.encoding.decision((left,front,right),"adaptive")
            new = s.choose((front,left,right))
            for key in ("turn","span_m","tied","last_input_ms","motor_spikes"):
                self.assertEqual(new[key],old[key])

    def test_front_wraps(self):
        self.assertIn(359,s.indices(0))
        self.assertIn(0,s.indices(0))
        self.assertNotIn(180,s.indices(0))

    def test_extra_angles(self):
        for n in (5,7,9):
            for pair,turn in [((1.5,3.5),"RIGHT"),((3.5,1.5),"LEFT")]:
                vec = (.65,)+(3.5,)*(n-3)+pair
                self.assertTrue(s.choose(vec[:-2])["tied"])
                self.assertEqual(s.choose(vec)["turn"],turn)
                self.assertEqual(s.choose(vec)["events"],n)

    def test_range_and_tie(self):
        self.assertEqual(s.choose((.65,3.5,3.5))["turn"],"LEFT")
        self.assertEqual(s.choose((.65,3.5,3.5,2.5,3.5))["span_m"],3.35)

    def test_invalid(self):
        for x in [(.65,1.5),(.65,1.5,float("nan")),(.4,2.,2.),(.65,.7,3.5)]:
            with self.assertRaises(ValueError):
                s.choose(x)

    def test_trajectory(self):
        boxes = s.b.scene("far",1,.5,.5)
        for mode in ("raw","ticks"):
            ref = s.b.simulate(boxes,mode,42)
            result = s.rollout(boxes,42,ref["turn"])
            self.assertEqual(result,{k:ref[k] for k in result})

    def test_summary(self):
        rows = [dict(split="original", layout=kind,seed=(kind,i),sectors=n,
                     outcome="FINISH" if i==0 or n>3 else "STOP",tied=False,
                     last_input_ms=19) for kind in s.b.TYPES for n in s.COUNTS for i in range(2)]
        rows += [dict(r,split="new",layout="sweep") for r in rows[:8]]
        self.assertEqual(list(s.summarize(rows))[-1]["gained"],1)
