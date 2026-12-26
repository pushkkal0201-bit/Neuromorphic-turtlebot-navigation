import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
import detect015 as d


def sequence(bits, dt=.2):
    return d.detect(np.where(np.array(bits)[:,None],.18,.23),np.arange(len(bits))*dt)


def fixture(folder):
    rows = []
    for cm in (18,23,27):
        x = np.full((40,360),np.inf)
        x[:,70:111] = cm/100
        x[:,269] = cm/100
        with (folder/f"scan_{cm}cm.csv").open("w",newline="") as f:
            w = csv.writer(f)
            w.writerow(["stamp_s"]+[f"ray_{k}" for k in range(360)])
            w.writerows([i*.2,*r] for i,r in enumerate(x))
        for name,i in d.SIDES:
            rows.append(dict(target=name,nominal_m=cm/100,scans=40,detected=40,
                             center_hits=40,median_rays=41 if i==90 else 1,
                             center_mean_m=cm/100,below_20cm=40 if cm==18 else 0,
                             isolated=40 if cm==18 and i==269 else 0))
    d.save(folder/"summary.csv",rows)


class Tests(unittest.TestCase):
    def test_boundary(self):
        self.assertFalse(d.detect(np.full((4,1),.2),np.arange(4)*.2)["raw"].any())

    def test_moving_return(self):
        out = d.detect(np.where(np.eye(4),.18,.27),np.arange(4)*.2)
        self.assertEqual(out["raw"].sum(),4)
        for m in d.METHODS[1:]:
            self.assertFalse(out[m].any())

    def test_persistent(self):
        out = sequence([1]*40)
        self.assertEqual([int(out[m].sum()) for m in d.METHODS],[40,39,39,20])

    def test_vote(self):
        out = sequence([1,0,1])
        self.assertTrue(out["vote"][-1,0])
        self.assertFalse(out["lif"].any())

    def test_time(self):
        self.assertTrue(sequence([1,1])["lif"].any())
        self.assertFalse(sequence([1,1],.30)["lif"].any())

    def test_bad_data(self):
        for x,t in [([.18,.18],[0,0]),([.18,.18],[0,.6]),([.18,np.nan],[0,.2])]:
            with self.assertRaises(ValueError):
                d.detect(np.array(x)[:,None],t)

    def test_short_target(self):
        rows = list(d.score(np.array([[.18],[.25]]),np.array([0.,.2]),True))
        self.assertEqual([r["miss"] for r in rows],[0,1,1,1])

    def test_recordings(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            fixture(folder)
            r = d.evaluate(d.recordings(folder))
            self.assertEqual(len(r),24)
            self.assertEqual(sum(a["miss"]+a["false_alarm"] for a in r),0)
            self.assertEqual([a["latency_ms"] for a in r[:4]],[0,200,200,200])
            refs = d.read(folder/"summary.csv")
            refs[0]["below_20cm"]=0
            d.save(folder/"summary.csv",refs)
            with self.assertRaises(ValueError):
                list(d.recordings(folder))

    def test_reference(self):
        rows = d.evaluate(d.synthetic())
        self.assertEqual(len(rows),2880)
        summary = [{k:str(v) for k,v in r.items()} for r in d.summarize(rows)]
        self.assertEqual(summary,d.read(d.HERE/"reference/summary.csv"))
