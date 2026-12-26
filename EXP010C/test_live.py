import json
from math import cos, sin
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch
import live as d

ZERO = (0., 0., 0.)


def scan(t, k=0):
    return d.h.b.scan(ZERO, t.boxes, k, 0.)


class LiveTests(unittest.TestCase):
    def test_reference_commands(self):
        for side in ("left", "right"):
            t = d.Live(side)
            noise = d.g.np.random.default_rng(71).normal(0, .01, (127, 360))
            def sensor(k, xyz):
                return d.h.b.scan(xyz, t.boxes, k, noise[k])
            ref, commands = d.nav.simulate("dynamic", t.boxes, sensor)
            x = y = yaw = 0.
            rows = []
            for k, expected in enumerate(commands):
                xyz = x, y, yaw
                row = t.step(sensor(k, xyz), xyz)
                rows.append(row)
                v, w = row["linear"], row["angular"]
                self.assertEqual((v,w), expected)
                self.assertTrue(0 <= v <= .10 and abs(w) <= .4)
                x += .2*v*cos(yaw)
                y += .2*v*sin(yaw)
                yaw += .2*w
            self.assertEqual(rows[0]["turn"], "LEFT" if side=="right" else "RIGHT")
            self.assertEqual(rows[-1]["phase"], "FINISH")
            self.assertEqual(commands[-1], (0,0))
            self.assertEqual(sum(r["inputs"] for r in rows), ref["inputs"])
            self.assertEqual(sum(r["left_spikes"]+r["right_spikes"] for r in rows), ref["motor"])
            with TemporaryDirectory() as tmp, patch("builtins.print"):
                d.report(Path(tmp), t, rows, "FINISH")
                self.assertEqual(json.loads(Path(tmp,"summary.json").read_text())["samples"], len(rows))
                self.assertNotIn("__DATA__", Path(tmp,"replay.html").read_text())

    def test_wrong_scene(self):
        with self.assertRaises(ValueError):
            d.Live("left").step(scan(d.Live("right")), ZERO)

    def test_close_stop(self):
        t = d.Live("right")
        t.step(scan(t), ZERO)
        msg = scan(t, 1)
        msg.ranges[90] = .18
        r = t.step(msg, ZERO)
        self.assertEqual((r["phase"], r["linear"], r["angular"]), ("CLOSE_STOP", 0, 0))

    def test_invalid_scan(self):
        t = d.Live("right")
        m = scan(t)
        m.ranges[60] = float("nan")
        with self.assertRaises(ValueError):
            t.step(m, ZERO)

    def test_duplicate(self):
        t = d.Live("right")
        t.step(scan(t), ZERO)
        with self.assertRaises(d.Abort):
            t.step(scan(t), ZERO)

    def test_stale(self):
        with self.assertRaises(d.Abort):
            d.check_fresh(10, 10, 8, 0)

    def test_competing(self):
        n = MagicMock()
        n.get_subscriptions_info_by_topic.return_value = [MagicMock(
            node_name="ros_gz_bridge",topic_type="geometry_msgs/msg/TwistStamped")]
        n.get_publishers_info_by_topic.return_value = [MagicMock(node_name="teleop")]
        with self.assertRaises(d.Abort):
            d.check_graph(n)

    def test_check(self):
        self.session("--check")

    def test_interrupt(self):
        self.session("--gazebo-drive")

    def session(self, mode):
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
            m=scan(d.Live("right"),next(counter))
            p=O(position=O(x=0,y=0),orientation=O(x=0,y=0,z=0,w=1))
            subs["/odom"](O(header=m.header,pose=O(pose=p),twist=twist()))
            subs["/scan"](m)
        ros.spin_once.side_effect=spin
        def pose(name):
            return (*{"burger":(0.,0.,.01),"d_front":(.8,0,.25),"d_flank":(1.86676,-1.86676,.25)}[name],0,0,0)
        with TemporaryDirectory() as tmp,patch.dict(d.sys.modules,modules),patch.object(
                d.sys,"argv",["live.py",mode,"--side","right"]),patch.object(d.g,"place"),patch.object(
                d.g,"gz",return_value="  - ground_plane\n  - burger\n  - d_front\n  - d_flank"),patch.object(
                d.g,"pose_of",pose),patch.object(d.time,"sleep"),patch.object(d,"HERE",Path(tmp)),patch("builtins.print"):
            if mode=="--check":
                d.main()
                node.create_publisher.assert_not_called()
                return
            with self.assertRaises(KeyboardInterrupt):
                d.main()
        cmds=[a.args[0].twist for a in pub.publish.call_args_list]
        self.assertEqual(cmds[0].angular.z,.4)
        self.assertEqual(len(cmds),6)
        self.assertTrue(all(m.linear.x==m.angular.z==0 for m in cmds[1:]))
