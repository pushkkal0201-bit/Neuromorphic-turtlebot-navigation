import unittest
from types import SimpleNamespace as O
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import probe024 as p


class Node:
    def __init__(self):
        self.callbacks = {}
        self.k = 0
        self.pubs = 0
        self.speed = 0.

    def create_subscription(self, kind, topic, callback, qos):
        self.callbacks[topic] = callback

    def count_publishers(self, topic):
        return self.pubs

    def spin(self, node, timeout_sec):
        header = O(stamp=O(sec=10+self.k//5,nanosec=200000000*(self.k%5)))
        self.k += 1
        pos = O(x=0.,y=0.)
        q = O(x=0.,y=0.,z=0.,w=1.)
        twist = O(linear=O(x=self.speed,y=0.),angular=O(z=0.))
        self.callbacks["/odom"](O(header=header,pose=O(pose=O(position=pos,orientation=q)),
                                   twist=O(twist=twist)))
        x = np.full(360,np.inf)
        x[[358,359,0,1,2]] = .64
        self.callbacks["/scan"](O(header=header,ranges=x,range_min=.12,range_max=3.5,
                                   angle_min=0.,angle_increment=6.28/359))


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.x = np.full((40,360),np.inf)
        self.t = np.arange(40)*.2
        self.windows = [("full",slice(None))]
        self.node = Node()

    def listen(self):
        return p.listen(self.node,self.node.spin,None,None,None)

    def test_listener(self):
        x,t = self.listen()
        self.assertEqual(set(self.node.callbacks),{"/scan","/odom"})
        self.assertEqual(p.analyze("live",x,t,self.windows)[2]["alarm_frames"],0)

    def test_velocity(self):
        self.node.pubs = 1
        with self.assertRaises(ValueError):
            self.listen()

    def test_motion(self):
        self.node.speed = .1
        with self.assertRaises(ValueError):
            self.listen()

    def test_gap(self):
        self.t[20:] += .2
        with self.assertRaises(ValueError):
            p.analyze("live",self.x,self.t,self.windows)

    def test_bad_scan(self):
        self.x[1,3] = np.nan
        with self.assertRaises(ValueError):
            p.analyze("live",self.x,self.t,self.windows)

    def test_narrow(self):
        self.x[:,269] = .18
        row = p.analyze("test",self.x,self.t,self.windows)[2]
        self.assertEqual((row["first_ms"],row["unsupported"]),(200,0))

    def test_broad(self):
        self.x[:,82:98] = .18
        self.assertEqual(p.analyze("test",self.x,self.t,self.windows)[2]["first_ms"],0)

    def test_replay(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            summary = []
            for cm in (18,23,27):
                self.x[:,80:101] = self.x[:,269] = cm/100
                np.savetxt(folder/f"scan_{cm}cm.csv",np.column_stack((self.t,self.x)),
                           delimiter=",",header="stamp_s,"+",".join(f"ray_{i}" for i in range(360)),comments="")
                for label,i in p.r.io.SIDES:
                    summary.append(p.station.analyze(list(zip(self.t,self.x)),label,i,cm/100))
            p.r.io.save(folder/"summary.csv",summary)
            rows = p.replay(folder)
            self.assertEqual(len(rows),18)
            self.assertEqual(sum(row["alarm_frames"]>0 for row in rows),6)

    def test_synthetic(self):
        rows, summary = p.validate()
        self.assertEqual(len(rows),648)
        self.assertEqual({r["seed"] for r in rows},set(range(48,60)))
        self.assertEqual([{k:str(v) for k,v in row.items()} for row in summary],
                         p.r.io.read(p.HERE/"reference/summary.csv"))
