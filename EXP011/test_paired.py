import unittest
from unittest.mock import patch
import paired as p
import verify011 as v


class PairedTests(unittest.TestCase):
    def test_design(self):
        cases = list(p.cases())
        self.assertEqual(len(cases),120)
        self.assertEqual(len({c["seed"] for c,_ in cases}),120)
        self.assertEqual(cases,list(p.cases()))
        for i in range(0,120,10):
            boxes = cases[i][1]
            self.assertEqual(cases[i+5][1],tuple((x,-y) for x,y in boxes))
            self.assertEqual([c["noise_cm"] for c,_ in cases[i:i+5]],[0,1,1,3,3])

    def test_threshold(self):
        self.assertEqual(p.raw_correction([3.5,.5,.51])[2],[0,1])
        self.assertEqual(p.raw_correction([3.5,.51,.5])[2],[1,0])
        self.assertEqual(p.raw_choose([.65,2.5,3.5])["turn"],"RIGHT")

    def test_no_spiking_in_raw(self):
        _,boxes = next(p.cases())
        def sensor(k, xyz):
            return p.nav.h.b.scan(xyz,boxes,k,0.)
        with patch.object(p.nav.h.encoding,"Motor",side_effect=AssertionError):
            row, _ = p.run("raw",boxes,sensor)
        self.assertEqual((row["motor"],row["inputs"]),(0,0))

    def test_restore_on_error(self):
        original = p.nav.h.choose, p.nav.h.correction
        with self.assertRaises(RuntimeError):
            p.run("raw",(),unavailable)
        self.assertEqual(original,(p.nav.h.choose,p.nav.h.correction))

    def test_matched_pair(self):
        item = list(p.cases())[4]
        a,b = p.evaluate(item)
        self.assertEqual(a["seed"],b["seed"])
        self.assertEqual(a["identical"],b["identical"])
        self.assertGreater(b["motor"],0)
        self.assertAlmostEqual(b["path_m"],round(b["path_m"]/.02)*.02)
        self.assertEqual([a,b],p.evaluate(item))

    def test_partial(self):
        with self.assertRaises(ValueError):
            v.check([])

    def test_duplicate(self):
        rows = v.read(p.HERE/"reference/trials.csv")
        rows[1] = rows[0]
        with self.assertRaises(ValueError):
            v.check(rows)

    def test_stop_replay(self):
        rows = v.read(p.HERE/"reference/trials.csv")
        r = next(r for r in rows if r["outcome"]=="CLOSE_STOP")
        stop, = v.diagnose([r])
        self.assertLess(stop["noisy_min_m"],.2)
        self.assertGreater(stop["clean_min_m"],.2)


def unavailable(*args):
    raise RuntimeError("No sensor")


if __name__ == "__main__":
    unittest.main()
