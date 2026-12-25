import unittest
import run as e


class EncodingTests(unittest.TestCase):
    def test_bounds(self):
        for m in e.MODES[1:]:
            for i in range(120,3501):
                ticks, decoded, _ = e.encode((i/1000,.65,3.5),m)
                self.assertTrue(all(10<=t<=190 for t in ticks))
                self.assertTrue(all(0<=v<=3.350001 for v in decoded))

    def test_invalid(self):
        for bad in (.119,3.51,float("inf"),float("nan")):
            with self.assertRaises(ValueError):
                e.encode((bad,.65,3.5),"adaptive")
        with self.assertRaises(ValueError):
            e.decision((1.5,.35,3.5),"fixed")

    def test_shared_scale(self):
        for v in (1.47,2.15,2.151,2.5,3.499):
            ticks, _, span = e.encode((v,.65,3.5),"adaptive")
            self.assertEqual(span,2 if v<=2.15 else e.FULL)
            self.assertLess(ticks[0],ticks[2])
            self.assertEqual(ticks[2],190)

    def test_mirrors(self):
        for m in e.MODES:
            self.assertEqual(e.decision((1.47,.65,3.5),m)["turn"],"RIGHT")
            self.assertEqual(e.decision((3.5,.65,1.47),m)["turn"],"LEFT")
            self.assertEqual(e.decision((3.5,.65,3.5),m)["turn"],"LEFT")

    def test_order_within_scan(self):
        for m in e.MODES[1:]:
            for i in range(101,350):
                ticks,_,_ = e.encode((i/100,.65,(i+1)/100),m)
                self.assertLessEqual(ticks[0],ticks[2])

    def test_replay(self):
        # Synthetic sector triples only.
        row = dict(stamp_ns="1",left_m="2.50",front_m=".65",right_m="3.5",
                   raw="RIGHT",ticks="LEFT",snn="LEFT")
        out, = e.replay([row])
        self.assertEqual(out["adaptive"],"RIGHT")
        self.assertEqual(out["fixed"],"LEFT")
        with self.assertRaises(ValueError):
            list(e.replay([dict(row,raw="LEFT")]))

    def test_paired_scene(self):
        boxes = e.b.scene("far",1,.5,.5)
        rows = [dict(case="example",layout="far",seed=42,box_x=boxes[1][0],
                     box_y=boxes[1][1],**e.b.simulate(boxes,m,42)) for m in e.b.MODES]
        group = {r["mode"]:r for r in e.paired(rows)}
        self.assertEqual(group["adaptive"]["outcome"],"FINISH")
        self.assertNotEqual(group["fixed"]["outcome"],"FINISH")
        rows[0]["seed"]=43
        with self.assertRaises(ValueError):
            list(e.paired(rows))

    def test_reproducibility(self):
        self.assertEqual(list(e.noise()),list(e.noise()))
