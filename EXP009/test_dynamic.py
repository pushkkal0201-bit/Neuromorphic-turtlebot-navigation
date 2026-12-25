import unittest
import numpy as np
import navigation as n
import benchmark009 as bench


class DynamicTests(unittest.TestCase):
    def test_separate_streams(self):
        sets=[]
        for split,(_,pairs) in bench.SPLITS.items():
            batch=list(bench.cases(split))
            self.assertEqual(batch,list(bench.cases(split)))
            self.assertEqual(len(batch),18*pairs)
            sets.append({c["seed"] for c,_ in batch})
            self.assertEqual(len(sets[-1]),6*pairs)
        self.assertTrue(sets[0].isdisjoint(sets[1]))

    def test_switch_once(self):
        prefer_right=np.where(n.CANDIDATES<0,.4,.1)
        for mode in n.MODES[1:]:
            p=n.Planner(mode,1)
            p.update(prefer_right,0,False)
            self.assertEqual(p.sign,1)
            p.update(prefer_right,1,False)
            for i in range(2,8):
                p.update(-prefer_right,i,True)
            self.assertEqual(p.sign,-1 if mode=="dynamic" else 1)
            self.assertGreater(p.target*p.sign,0)

    def test_median(self):
        p=n.Planner("dynamic",1)
        a=np.zeros(len(n.CANDIDATES))
        b=a.copy()
        b[0]=1.
        for i,v in enumerate((a,a,b)):
            p.update(v,i,True)
        self.assertEqual(p.target,.8)
        p.update(b,3,True)
        self.assertEqual(p.target,.68)

    def test_raw_stop(self):
        boxes=((.8,0.),(1.5,1.5))
        def scan(k,pose):
            msg=n.h.b.scan(pose,boxes,k,np.zeros(360))
            if k==14:
                msg.ranges[130]=.19
            return msg
        for mode in n.MODES:
            row,commands=n.simulate(mode,boxes,scan)
            self.assertEqual(row["outcome"],"CLOSE_STOP")
            self.assertEqual(commands[-1],(0.,0.))

    def test_speed_bounds(self):
        boxes=((.8,0.),(1.5,1.5))
        def scan(k,pose):
            return n.h.b.scan(pose,boxes,k,np.zeros(360))
        for m in n.MODES:
            row,cmd=n.simulate(m,boxes,scan)
            self.assertTrue(all(0<=v<=.1 and abs(w)<=.4 for v,w in cmd))
            self.assertTrue(all(abs(w)<=.20 for v,w in cmd if v>0))
            self.assertEqual(row["inputs"],3*row["active"]+4*row["wide_frames"])

    def test_original_baseline(self):
        case,boxes=next(bench.cases("development"))
        def scan(k,pose):
            return n.h.b.scan(pose,boxes,k,np.zeros(360))
        original,cmd=n.old.simulate("path_gate",boxes,scan)
        new,actual=n.simulate("path_gate",boxes,scan)
        self.assertEqual(cmd,actual)
        for key in original:
            self.assertEqual(original[key],new[key])

    def test_partial_summary(self):
        batch=list(bench.paired(*next(bench.cases("development"))))
        group=list(bench.summarize(batch))
        self.assertEqual(len(group),12)
        self.assertTrue(all(r["n"]==1 for r in group))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            n.Planner("unknown",1)

    def test_extra_sector(self):
        boxes=((.8,0.),(.35,.21))
        msg=n.h.b.scan((0,0,0),boxes,0,np.zeros(360))
        self.assertEqual(n.width(msg),7)
        msg=n.h.b.scan((0,0,0),boxes[:1],0,np.zeros(360))
        self.assertEqual(n.width(msg),3)

    def test_prediction_mirror(self):
        for sign in (-1,1):
            msg=n.h.b.scan((0,0,0),((.8,0),(1.,sign)),0,np.zeros(360))
            score=n.scores(msg,(0.,0.,0.))
            self.assertTrue(np.isfinite(score).all())
            self.assertLess(n.CANDIDATES[score.argmax()]*sign,0)
