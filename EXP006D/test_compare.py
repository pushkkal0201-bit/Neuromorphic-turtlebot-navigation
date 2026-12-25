import unittest
import numpy as np
from benchmark import START, scan, scene, simulate, clearance, latency, rule, MODES
from probe import check_scene, compare


class Comparison(unittest.TestCase):
    def test_axis(self):
        msg=scan(START,[(1,0)],0,np.zeros(360))
        self.assertAlmostEqual(msg.ranges[0],.632)
        self.assertTrue(np.isinf(msg.ranges[90]))

    def test_geometry(self):
        self.assertAlmostEqual(clearance((.65,0.,0.),[(1.,0.)]),0.)

    def test_tie(self):
        self.assertEqual(latency(2.47),latency(3.5))
        self.assertEqual(rule((2.47,.63,3.5),"ticks"),"LEFT")
        self.assertEqual(rule((2.47,.63,3.5),"raw"),"RIGHT")

    def test_mirrors(self):
        for sign,expected in [(1,"RIGHT"),(-1,"LEFT")]:
            msg=scan(START,scene("near",sign,.5,.5),0,np.zeros(360))
            r=compare(msg)
            for mode in MODES:
                self.assertEqual(r[mode],expected)

    def test_far_probe(self):
        msg=scan(START,scene("far",1,.5,.5),0,np.zeros(360))
        r=compare(msg)
        self.assertEqual((r["raw"],r["ticks"],r["snn"]),("RIGHT","LEFT","LEFT"))

    def test_pair(self):
        boxes=scene("far",1,.5,.5)
        a,b,c=[simulate(boxes,m,123) for m in MODES]
        for field in ("left_m","front_m","right_m"):
            self.assertEqual(a[field],b[field])
            self.assertEqual(b[field],c[field])
        self.assertEqual(a["outcome"],"FINISH")
        self.assertEqual(b["outcome"],c["outcome"])
        self.assertNotEqual(b["outcome"],"FINISH")

    def test_scene(self):
        s="  - ground_plane\n  - burger\n"
        check_scene(s,True)
        with self.assertRaises(SystemExit):
            check_scene(s+"  - test_obstacle",True)
        check_scene(s+"  - d_front\n  - d_flank",False)

    def test_reproducible(self):
        boxes=scene("offset",1,.5,.5)
        self.assertEqual(simulate(boxes,"snn",12),simulate(boxes,"snn",12))
