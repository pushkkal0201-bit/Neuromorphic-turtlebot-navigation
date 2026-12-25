import unittest
from unittest.mock import patch
import numpy as np
import sweep as s
from coverage_study import b


def scan(a,k=0):
    boxes = ((.8,0.),s.target(a)[:2])
    msg = b.scan((0,0,0),boxes,k,np.random.default_rng(k).normal(0,.01,360))
    msg.angle_increment = float(np.float32(msg.angle_increment))
    return msg


class SweepTests(unittest.TestCase):
    def test_six_angles(self):
        for a in s.ANGLES:
            rows = [s.compare(scan(a,k),a) for k in range(20)]
            result = s.summarize(rows)
            self.assertEqual(result["aligned"],20)
            self.assertEqual(result["away_7"],20)
            self.assertEqual(result["ties_7"],0)
            self.assertEqual(result["ties_3"],0 if abs(a)==45 else 20)
            self.assertEqual(result["away_3"],20 if abs(a)==45 or a<0 else 0)
            self.assertEqual(result["events_7"],140)
            self.assertEqual(result["motor_spikes_7"],20)
            self.assertEqual(result["switches_7"],0)

    def test_wrong_angle(self):
        for a in s.ANGLES:
            self.assertFalse(s.compare(scan(a),-a)["aligned"])

    def test_pose(self):
        text = "Warning [Utils.cc:132]\nModel: [66]\n  - Pose [ XYZ (m) ] [ RPY (rad) ]:\n    [1.170000 1.170000 0.250000]\n    [-0.000000 0.000000 0.000000]\n"
        self.assertEqual(s.parse_pose(text),(1.17,1.17,.25,0,0,0))
        with self.assertRaises(ValueError):
            s.parse_pose("No model")

    def test_bad_scan(self):
        msg = scan(30)
        msg.ranges[0] = np.nan
        with self.assertRaises(ValueError):
            s.sectors(msg)

    def test_interrupt(self):
        moves = []
        def stop(angle):
            raise KeyboardInterrupt
        old = (1.17,1.17,.25)
        with patch("builtins.print"), self.assertRaises(KeyboardInterrupt):
            s.sweep(old,stop,moves.append)
        self.assertEqual(moves,[s.target(30),old])

    def test_rejected_service(self):
        with patch.object(s,"gz",return_value="data: false"), self.assertRaises(RuntimeError):
            s.place(s.target(30))

    def test_only_flank(self):
        xyz = s.target(-60)
        with patch.object(s,"gz",return_value="data: true") as gz, patch.object(
                s,"pose_of",return_value=(*xyz,0,0,0)),patch.object(s.time,"sleep"):
            s.place(xyz)
        self.assertIn('name:"d_flank"',gz.call_args.args[-1])
        self.assertIn("/world/default/set_pose",gz.call_args.args)

    def test_mock_ros_session(self):
        import csv
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace as Obj
        from unittest.mock import MagicMock
        node = MagicMock()
        node.count_publishers.return_value = 0
        subs = {}
        node.create_subscription.side_effect = lambda _,key,cb,q: subs.update({key:cb})
        ros = MagicMock()
        ros.create_node.return_value = node
        positions = [(1.17,1.17,.25)]
        counter = iter(range(200))
        def spin(*args,**kwargs):
            a = next((a for a in s.ANGLES if s.target(a)==positions[-1]),45)
            msg = scan(a,next(counter))
            subs["/odom"](Obj(header=msg.header))
            subs["/scan"](msg)
        ros.spin_once.side_effect = spin
        modules = {name:MagicMock() for name in ("rclpy.qos","sensor_msgs.msg","nav_msgs.msg")}
        modules["rclpy"] = ros
        def move(*args):
            if args[0]=="model":
                return "  - ground_plane\n  - burger\n  - d_front\n  - d_flank"
            xyz = tuple(float(v.split(":")[1]) for v in args[-1].split("{")[1].split("}")[0].split(","))
            positions.append(xyz)
            return "data: true"
        def pose(name):
            xyz = {"d_front":(.8,0,.25),"burger":(0,0,.01),"d_flank":positions[-1]}[name]
            return (*xyz,0,0,0)
        with TemporaryDirectory() as tmp, patch.dict(s.sys.modules,modules), patch.object(
                s.sys,"argv",["sweep.py","--sweep"]), patch.object(s,"gz",move), patch.object(
                s,"pose_of",pose), patch.object(s,"verify_pose"), patch.object(s,"HERE",Path(tmp)), patch.object(
                s.time,"sleep"), patch("builtins.print"):
            s.main()
            for file,n in (("scans",120),("summary",6)):
                with next(Path(tmp).rglob(file+".csv")).open() as f:
                    self.assertEqual(len(list(csv.DictReader(f))),n)
        node.create_publisher.assert_not_called()
        self.assertEqual(positions[-1],positions[0])
