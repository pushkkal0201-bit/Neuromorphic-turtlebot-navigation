import unittest
from unittest.mock import patch, Mock
import xml.etree.ElementTree as ET
import numpy as np
import crossing025 as c

NAME = "exp025_123"
ROBOT = (0,0,.01,0,0,0)


def fixture(distance=.18):
    frames = []
    for i in range(c.N):
        scan = np.full(360,np.inf)
        scan[0] = .64
        x = -.60+.08*.2*i
        angle = np.arctan2(distance,x)
        idx = round(angle/c.s.ANGLES[1])
        scan[idx-2:idx+3] = np.hypot(x,distance)
        frames.append((100+.2*i,scan))
    return frames


class Tests(unittest.TestCase):
    def test_complete(self):
        rows,trace = c.analyze(fixture())
        self.assertEqual(len(trace),80)
        self.assertEqual(len(rows),5)
        self.assertTrue(all(r["first_ms"] == 0 for r in rows))
        self.assertEqual(rows[3]["unsupported"],0)

    def test_missed_threshold(self):
        with self.assertRaisesRegex(ValueError,"20 cm"):
            c.analyze(fixture(.25))

    def test_stationary(self):
        frames = fixture()
        with self.assertRaisesRegex(ValueError,"unconfirmed"):
            c.analyze([(t,frames[37][1]) for t,_ in frames])

    def test_gap(self):
        frames = fixture()
        frames[1] = frames[0]
        with self.assertRaisesRegex(ValueError,"uninterrupted"):
            c.analyze(frames)

    def test_invalid(self):
        frames = fixture()
        frames[0][1][0] = np.nan
        with self.assertRaises(ValueError):
            c.analyze(frames)

    def test_model(self):
        root = ET.fromstring(c.model(NAME,ROBOT)).find("model")
        self.assertEqual(root.get("name"),NAME)
        self.assertIsNone(root.find(".//collision"))
        self.assertEqual(root.findtext("plugin/initial_linear"),"0.08 0 0")
        self.assertIn(NAME,root.findtext("plugin/topic"))
        self.assertEqual(root.findtext("link/gravity"),"false")

    def test_reject_name(self):
        with self.assertRaises(ValueError):
            c.cleanup("burger")

    def test_occupied(self):
        with patch.object(c.s,"names",return_value=c.SCENE|{NAME}),patch.object(c.subprocess,"run") as spawn:
            with self.assertRaises(ValueError):
                c.crossing(NAME,ROBOT,Mock())
            spawn.assert_not_called()

    def test_interrupt(self):
        with patch.object(c.s,"names",return_value=c.SCENE),patch.object(c.subprocess,"run"),patch.object(c,"cleanup") as clean:
            with self.assertRaises(KeyboardInterrupt):
                c.crossing(NAME,ROBOT,Mock(side_effect=KeyboardInterrupt))
            clean.assert_called_once_with(NAME)

    def test_remove(self):
        with patch.object(c.s,"names",side_effect=[c.SCENE|{NAME},c.SCENE]),patch.object(c.s.g,"gz") as call,patch.object(c.time,"sleep"):
            c.cleanup(NAME)
            self.assertIn(NAME,call.call_args.args[-1])

    def test_motion_check(self):
        with patch.object(c.s,"names",return_value=c.SCENE),patch.object(c.s.g,"pose_of",return_value=(1,0,0,0,0,0)),patch.object(c,"crossing") as spawn:
            with self.assertRaises(ValueError):
                c.run(None,None,{},True)
            spawn.assert_not_called()
