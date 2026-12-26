from pathlib import Path
from types import SimpleNamespace as O
from unittest.mock import patch
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET
import numpy as np
import stationary014 as a

ROBOT = (0,0,.01,0,0,0)


def samples(n=4, distance=.18):
    r = np.full(360,np.inf)
    r[70:111] = distance
    r[269] = distance
    return [(i*.2,r.copy()) for i in range(n)]


class Tests(unittest.TestCase):
    def test_sdf(self):
        root = ET.fromstring(a.model("test",ROBOT,.18))
        self.assertEqual(len(root.findall(".//visual")),2)
        self.assertFalse(root.findall(".//collision"))
        self.assertEqual(root.findtext("model/static"),"true")

    def test_alignment(self):
        for d in a.DISTANCES:
            for (_,x,y,_),(_,i,_) in zip(a.targets(ROBOT,d),a.SIDES):
                self.assertAlmostEqual((x+.032),d*np.cos(a.ANGLES[i]))
                self.assertAlmostEqual(abs(y)-.01,d*abs(np.sin(a.ANGLES[i])))

    def test_threshold(self):
        self.assertEqual(a.analyze(samples(5,.2),"broad",90,.2)["below_20cm"],0)
        self.assertEqual(a.analyze(samples(),"broad",90,.18)["isolated"],0)

    def test_streak(self):
        f = samples()
        f[1][1][269] = np.inf
        r = a.analyze(f,"narrow",269,.18)
        self.assertEqual((r["detected"],r["isolated"],r["peak_same_ray"]),(3,3,2))

    def test_missed(self):
        r = a.analyze(samples(5, np.inf),"narrow",269,.18)
        self.assertEqual((r["detected"],r["center_mean_m"]),(0,""))

    def test_motion(self):
        odom = O(twist=O(twist=O(linear=O(x=.1,y=0),angular=O(z=0))))
        with patch.object(a,"pose",return_value=(0,0,0)), self.assertRaises(ValueError):
            a.still(odom,(0,0,0))

    def test_protected_names(self):
        with self.assertRaises(ValueError):
            a.cleanup("burger")

    def test_interrupted(self):
        with patch("builtins.print"), patch.object(a,"names",return_value=set()), patch.object(a,"cleanup") as cleanup, \
             patch.object(a.subprocess,"run",side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            a.measure(ROBOT,.18,None,None,[])
        self.assertRegex(cleanup.call_args.args[0],r"^exp014_\d+$")

    def test_mock_measure(self):
        with TemporaryDirectory() as d, patch.object(a.time,"time_ns",return_value=55), \
             patch.object(a,"names",side_effect=[set(),{"exp014_55"}]), \
             patch.object(a,"cleanup") as cleanup, patch.object(a.subprocess,"run"), \
             patch.object(a.time,"sleep"), patch("builtins.print"):
            rows = []
            a.measure(ROBOT,.18,lambda n,*args:samples(n),Path(d),rows)
            cleanup.assert_called_once_with("exp014_55")
            self.assertEqual(len(rows),2)
            self.assertEqual(len(Path(d,"scan_18cm.csv").read_text().splitlines()),41)

    def test_obstructed(self):
        f = samples()
        for _,r in f:
            r[[358,359,0,1,2]] = .64
        with self.assertRaises(ValueError):
            a.ready(f)
