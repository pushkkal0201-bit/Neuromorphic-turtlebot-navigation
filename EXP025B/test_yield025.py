import unittest
from unittest.mock import Mock,patch
from types import SimpleNamespace as O
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
import yield025 as y


def trial_run():
    trial = y.Trial()
    x = yaw = dy = v = w = 0.
    for i in range(130):
        x += .2*v*np.cos(yaw)
        dy += .2*v*np.sin(yaw)
        yaw += .2*w
        z = np.full(360,np.inf)
        for px,py,width in ((.64-x,-dy,.18),(-.56+.016*i-x,.18-dy,.018)):
            a = np.arctan2(py,px)-yaw
            d = np.hypot(px,py)
            z[np.cos(y.s.ANGLES-a) > np.cos(np.arctan2(width,d))] = d
        row = trial.step(i*.2,z,(x,dy,yaw),v)
        v,w = row["linear"],row["angular"]
        if row["phase"] in y.END:
            break
    return trial


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trial = trial_run()

    def test_complete(self):
        self.assertEqual(self.trial.phase,"FINISH")
        self.assertEqual(list(dict.fromkeys(r["phase"] for r in self.trial.rows)),
                         ["WAIT","CREEP","HOLD","TURN","SETTLE","EXIT","FINISH"])

    def test_limits(self):
        for r in self.trial.rows:
            self.assertTrue(0 <= r["linear"] <= .045 and abs(r["angular"]) <= .32)
            if r["nearest_m"] <= .25 or r["phase"] in y.END:
                self.assertEqual((r["linear"],r["angular"]),(0,0))

    def test_artifacts(self):
        with TemporaryDirectory() as folder:
            y.report(Path(folder),self.trial,"test")
            for file in ("summary.json","trajectory.csv","path.svg","scans.npz"):
                self.assertTrue((Path(folder)/file).is_file())

    def test_interlock(self):
        for phase in ("WAIT","CREEP","HOLD","TURN","EXIT"):
            t = y.Trial()
            t.phase = phase
            row = t.step(0,np.full(360,.14),(0,0,0),0)
            self.assertEqual((row["phase"],row["linear"],row["angular"]),("STOP",0,0))

    def test_track_lost(self):
        t = y.Trial()
        t.phase = "CREEP"
        self.assertEqual(t.step(0,np.full(360,.65),(0,0,0),0)["phase"],"STOP")

    def test_gap(self):
        t = y.Trial()
        t.step(0,np.full(360,.65),(0,0,0),0)
        with self.assertRaises(y.Abort):
            t.step(.4,np.full(360,.65),(0,0,0),0)

    def test_invalid(self):
        for value in (np.nan,np.inf,.05):
            with self.assertRaises(y.Abort):
                y.Trial().step(0,np.full(360,value),(0,0,0),0)

    def test_missing_neural(self):
        t = y.Trial()
        t.phase,t.clear,t.front = "HOLD",2,True
        self.assertEqual(t.step(0,np.full(360,.65),(.05,0,0),0)["phase"],"STOP")

    def test_graph(self):
        node = Mock()
        node.get_subscriptions_info_by_topic.return_value = []
        with self.assertRaises(y.Abort):
            y.graph(node)

    def test_interrupt(self):
        node = Mock()
        def msg():
            return O(header=O(),twist=O(linear=O(),angular=O()))
        with patch.object(y.time,"sleep"), self.assertRaises(KeyboardInterrupt):
            y.drive(node,Mock(side_effect=KeyboardInterrupt),{},(0,0,0),y.Trial(),msg)
        calls = node.create_publisher.return_value.publish.call_args_list
        self.assertEqual(len(calls),5)
        for call in calls:
            m = call.args[0]
            self.assertEqual((m.twist.linear.x,m.twist.angular.z),(0,0))

    def test_stale(self):
        with self.assertRaises(y.Abort):
            y.check_fresh(3,0,3,0)

    def test_moving_start(self):
        with self.assertRaises(y.Abort):
            y.Trial().step(0,np.full(360,.65),(0,0,0),.02)


class StreamingTests(unittest.TestCase):
    def test_limits(self):
        y.watchdog(150,1.5,True)
        y.watchdog(8,8,False)
        for args, label in [((151,0,True),"wall limit"),((9,9,False),"Startup"),
                            ((62,1.501,True),"Scan progress")]:
            with self.assertRaisesRegex(y.Abort,label):
                y.watchdog(*args)

    def test_beam_equivalence(self):
        rng = np.random.default_rng(2502)
        x = rng.choice([.17,.19,.20,.21,.25,.26,.35,np.inf],(130,360))
        x[:12] = .23
        x[12:15, [358,359,0,1]] = .19
        t = np.arange(len(x))*.2
        ref = y.c.r.detect(x,t)["approach"]
        pair = y.c.r.a.detect(x,t,"motion_pair")
        stream = y.Stream()
        for i,z in enumerate(x):
            a,b = stream.step(z)
            np.testing.assert_array_equal(a,ref[i])
            np.testing.assert_array_equal(b,pair[i])

    def test_priming(self):
        a,b = y.Stream().step(np.full(360,.18))
        self.assertFalse(a.any() or b.any())

    def test_replay(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/"scans.npz"
            np.savez_compressed(path,ranges=np.stack(trial_run().frames))
            y.replay(path)
            np.savez_compressed(path,ranges=np.zeros((1,360)))
            with self.assertRaises(ValueError):
                y.replay(path)

    def test_stall_stops(self):
        node = Mock()
        node.create_publisher.return_value.get_subscription_count.return_value = 1
        trial = y.Trial()
        trial.rows.append({})
        def msg():
            return O(header=O(),twist=O(linear=O(),angular=O()))
        with patch.object(y.time,"sleep"),patch.object(y.time,"monotonic",side_effect=[0,0,1.6]):
            with self.assertRaisesRegex(y.Abort,"Scan progress"):
                y.drive(node,Mock(),{},(0,0,0),trial,msg)
        self.assertEqual(trial.timing["since_step_s"],1.6)
        self.assertEqual(node.create_publisher.return_value.publish.call_count,5)
