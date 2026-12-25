import unittest
from types import SimpleNamespace
import study as s


class SelectiveTests(unittest.TestCase):
    def test_layouts(self):
        cases=list(s.cases())
        self.assertEqual(cases,list(s.cases()))
        self.assertEqual(len(set(c["seed"] for c in cases)),120)
        for a,b in zip(cases[::2],cases[1::2]):
            self.assertEqual(a["angle"],-b["angle"])
            self.assertEqual(a["offset_deg"],-b["offset_deg"])
            self.assertEqual(a["radius_m"],b["radius_m"])

    def test_tick_gate(self):
        for l in (1.1,1.35,2.15,2.51,3.49,3.5):
            for r in (l,min(l+.001,3.5),3.5):
                v=(.65,l,r)
                self.assertEqual(s.ambiguous(v),s.h.choose(v)["tied"])

    def test_boundary(self):
        for value,count in ((.55,7),(.551,3)):
            m=SimpleNamespace(ranges=[3.5,value])
            self.assertEqual(s.width("selective","PASS",m),count)
            self.assertEqual(s.width("tie","PASS",m),3)

    def test_far_has_no_corrections(self):
        for v in (.551,.8,1.5,2.16,3.5):
            self.assertEqual(s.h.correction((.7,v,v,v,3.5,3.5,v))[-1],[0,0])

    def test_switching(self):
        for c in list(s.cases())[:6]:
            rows=s.simulate(c,"selective")
            self.assertEqual(rows[0]["inputs"],3 if abs(c["angle"])==45 else 7)
            self.assertEqual(rows[0]["turn"],"LEFT" if c["angle"]<0 else "RIGHT")
            self.assertEqual(rows[-1]["phase"],"FINISH")
            self.assertTrue({0,3,7}.issubset({r["inputs"] for r in rows}))

    def test_event_accounting(self):
        for row in s.paired(next(s.cases())):
            self.assertEqual(row["inputs"],3*row["narrow"]+7*row["wide"])
            if row["mode"]=="selective":
                self.assertTrue(row["matched_commands"])

    def test_stop_retained(self):
        c=list(s.cases())[4]
        rows=s.simulate(c,"fixed3")
        self.assertEqual(rows[-1]["phase"],"CLOSE_STOP")
        self.assertEqual(rows[-1]["linear"],0)
        self.assertEqual(rows[-1]["angular"],0)

    def test_bad_mode(self):
        with self.assertRaises(ValueError):
            s.width("unknown","ARM",None)

    def test_non_tie_can_miss_a_second_flank(self):
        # Stress example outside the one-flank benchmark.
        v=(.65,1.8,3.5,3.5,1.3,3.5,3.5)
        self.assertFalse(s.ambiguous(v))
        self.assertEqual(s.h.choose(v[:3])["turn"],"RIGHT")
        self.assertEqual(s.h.choose(v)["turn"],"LEFT")
