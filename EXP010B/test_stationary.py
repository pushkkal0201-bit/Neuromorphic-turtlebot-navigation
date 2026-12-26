from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock,patch
from types import SimpleNamespace as Obj
import unittest
import numpy as np
import stationary as s


def sample(sign=1):
    b=s.h.b
    boxes=tuple((x-.2,y) for x,y in b.scene("far",sign,.5,.5))
    rng=np.random.default_rng(10)
    samples=[]
    for k in range(20):
        msg=b.scan((0,0,0),boxes,k,rng.normal(0,.01,360))
        msg.angle_increment=float(np.float32(msg.angle_increment))
        msg.ranges=np.array(msg.ranges,dtype=np.float32).tolist()
        samples.append((msg,(0.,0.,0.)))
    return samples


class StationaryTests(unittest.TestCase):
    def test_left(self):
        rows,pairs=s.analyze(sample(),"left")
        for r in rows:
            self.assertEqual((r["raw"],r["ticks"],r["snn"]),("RIGHT","LEFT","LEFT"))
            self.assertEqual(r["left_tick"],r["right_tick"])
            self.assertEqual(r["adaptive"],"RIGHT")
            self.assertEqual(r["initial"],"RIGHT")
        self.assertEqual(len(pairs),10)
        self.assertTrue(all(p["dynamic"]=="RIGHT" for p in pairs))

    def test_right(self):
        rows,pairs=s.analyze(sample(-1),"right")
        self.assertTrue(all(p["dynamic"]=="LEFT" for p in pairs))
        self.assertTrue(all(r["initial"]=="LEFT" for r in rows))

    def test_replay(self):
        samples=sample()
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"run"
            s.archive(path,samples,"left")
            self.assertEqual(s.analyze(samples,"left"),s.analyze(*s.load(path/"scans.npz")))

    def test_pose(self):
        with self.assertRaises(ValueError):
            s.inspect(sample()[0][0],(.4,0.,0.),"left")

    def test_wrong_scene(self):
        with self.assertRaises(ValueError):
            s.analyze(sample(),"right")

    def test_duplicate(self):
        samples=sample()
        samples[5]=samples[4]
        with self.assertRaises(ValueError):
            s.analyze(samples,"left")

    def test_bad_ranges(self):
        samples=sample()
        samples[1][0].ranges[0]=float("nan")
        with self.assertRaises(ValueError):
            s.analyze(samples,"left")

    def test_listener(self):
        node=MagicMock()
        subs={}
        node.create_subscription.side_effect=lambda _,key,cb,q:subs.update({key:cb})
        node.count_publishers.return_value=0
        stream=iter(sample())
        def spin(*args,**kwargs):
            m,_=next(stream)
            p=Obj(position=Obj(x=0,y=0),orientation=Obj(x=0,y=0,z=0,w=1))
            t=Obj(linear=Obj(x=0),angular=Obj(z=0))
            subs["/odom"](Obj(header=m.header,pose=Obj(pose=p),twist=Obj(twist=t)))
            subs["/scan"](m)
        modules={name:MagicMock() for name in ("rclpy.qos","nav_msgs.msg","sensor_msgs.msg")}
        with patch.dict(s.sys.modules,modules):
            self.assertEqual(len(s.acquire(node,spin)),20)
            stream=iter(sample())
            node.count_publishers.return_value=1
            with self.assertRaises(RuntimeError):
                s.acquire(node,spin)
        node.create_publisher.assert_not_called()
        node.create_client.assert_not_called()
