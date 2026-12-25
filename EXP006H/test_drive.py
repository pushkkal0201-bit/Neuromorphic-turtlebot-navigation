import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from math import cos,sin
import drive as d


def simulate(angle,n,seed):
    trial = d.Trial(angle,n)
    rng = d.g.np.random.default_rng(seed)
    x=y=h=0.
    rows=[]
    for k in range(127):
        msg=d.b.scan((x,y,h),trial.boxes,k,rng.normal(0,.01,360))
        row=trial.step(msg,(x,y,h))
        rows.append(row)
        if trial.phase in d.TERMINAL:
            return trial,rows
        x+=.2*row["linear"]*cos(h)
        y+=.2*row["linear"]*sin(h)
        h+=.2*row["angular"]
    raise AssertionError("No terminal state")


class TestDrive(unittest.TestCase):
    def test_trials(self):
        for angle in d.g.ANGLES:
            for n in (3,7):
                trial,rows=simulate(angle,n,71)
                if n==7:
                    self.assertEqual(rows[0]["turn"],"RIGHT" if angle>0 else "LEFT")
                    self.assertEqual(trial.phase,"FINISH")
                self.assertEqual((rows[-1]["linear"],rows[-1]["angular"]),(0,0))
                self.assertTrue(all(0<=r["linear"]<=.10 and abs(r["angular"])<=.4 for r in rows))

    def test_relative(self):
        x,y,h=d.relative((1,1,1.57079632679),(1,2,1.57079632679))
        self.assertAlmostEqual(x,1)
        self.assertAlmostEqual(y,0)
        self.assertAlmostEqual(h,0)

    def test_close(self):
        t=d.Trial(30,7)
        m=d.b.scan((0,0,0),t.boxes,0,0.)
        m.ranges[80]=.18
        self.assertEqual(t.step(m,(0,0,0))["phase"],"CLOSE_STOP")

    def test_stale(self):
        with self.assertRaises(d.Abort):
            d.check_fresh(10,10,8,0)

    def test_wrong_scene(self):
        t=d.Trial(30,7)
        m=d.b.scan((0,0,0),d.Trial(-30,7).boxes,0,0.)
        with self.assertRaises(d.Abort):
            t.step(m,(0,0,0))

    def test_duplicate(self):
        t=d.Trial(30,7)
        m=d.b.scan((0,0,0),t.boxes,0,0.)
        t.step(m,(0,0,0))
        with self.assertRaises(d.Abort):
            t.step(m,(0,0,0))

    def test_steering(self):
        self.assertEqual(d.correction((3.5,.4,3.5))[-1],[0,1])
        self.assertEqual(d.correction((3.5,3.5,.4))[-1],[1,0])

    def test_export(self):
        trial,rows=simulate(-60,7,1)
        from unittest.mock import patch
        with TemporaryDirectory() as tmp, patch("builtins.print"):
            d.report(Path(tmp),trial,rows,trial.phase)
            self.assertNotIn("__DATA__",Path(tmp,"replay.html").read_text())

    def test_interrupted_drive(self):
        from types import SimpleNamespace as O
        from unittest.mock import MagicMock,patch
        ros=MagicMock()
        node=ros.create_node.return_value
        pub=node.create_publisher.return_value
        pub.get_subscription_count.return_value=1
        bridge=O(node_name="ros_gz_bridge",topic_type="geometry_msgs/msg/TwistStamped")
        node.get_subscriptions_info_by_topic.return_value=[bridge]
        node.get_publishers_info_by_topic.side_effect=lambda t:[] if t=="/cmd_vel" else [bridge]
        subs={}
        node.create_subscription.side_effect=lambda _,key,cb,q:subs.update({key:cb})
        modules={k:MagicMock() for k in ("rclpy.signals","rclpy.qos","sensor_msgs.msg",
                                            "nav_msgs.msg","geometry_msgs.msg")}
        modules["rclpy"]=ros
        def twist():
            return O(header=O(),twist=O(linear=O(x=0.),angular=O(z=0.)))
        modules["geometry_msgs.msg"].TwistStamped=twist
        counter=iter(range(100))
        def spin(*args,**kwargs):
            if pub.publish.called:
                raise KeyboardInterrupt
            m=d.b.scan((0,0,0),d.Trial(30,7).boxes,next(counter),0.)
            p=O(position=O(x=0,y=0),orientation=O(x=0,y=0,z=0,w=1))
            subs["/odom"](O(header=m.header,pose=O(pose=p),twist=twist()))
            subs["/scan"](m)
        ros.spin_once.side_effect=spin
        def pose(name):
            return (*{"burger":(0.,0.,.01),"d_front":(.8,0,.25),"d_flank":(1.,1.,.25)}[name],0,0,0)
        with TemporaryDirectory() as tmp,patch.dict(d.sys.modules,modules),patch.object(
                d.sys,"argv",["drive.py","--gazebo-drive"]),patch.object(d.g,"place"),patch.object(
                d.g,"gz",return_value="  - ground_plane\n  - burger\n  - d_front\n  - d_flank"),patch.object(
                d.g,"pose_of",pose),patch.object(d.time,"sleep"),patch.object(d,"HERE",Path(tmp)),patch("builtins.print"):
            Path(tmp,"replay.html.in").write_text("__DATA__")
            with self.assertRaises(KeyboardInterrupt):
                d.main()
        cmds=[a.args[0].twist for a in pub.publish.call_args_list]
        self.assertEqual(cmds[0].angular.z,-.4)
        self.assertEqual(len(cmds),6)
        self.assertTrue(all(m.linear.x==m.angular.z==0 for m in cmds[1:]))
