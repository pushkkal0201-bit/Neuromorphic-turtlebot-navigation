import csv
import io
from math import inf, nan, pi
from types import SimpleNamespace as Obj
import unittest
from observe import Preview, sectors, collect


def scan(t=0, front=.65):
    values = [inf]*360
    for i in range(-12,13):
        values[i] = front
    return Obj(header=Obj(stamp=Obj(sec=0,nanosec=t)), ranges=values,
               range_min=.12, range_max=3.5, angle_min=0., angle_increment=6.28/359)


class TestPreview(unittest.TestCase):
    def test_wrap(self):
        msg = scan()
        msg.ranges[:3] = [inf]*3
        self.assertEqual(sectors(msg),(3.5,.65,3.5))

    def test_sides(self):
        msg = scan()
        msg.ranges[35:55] = [.4]*20
        self.assertEqual(sectors(msg),(.4,.65,3.5))
        self.assertEqual(Preview().accept(msg)["action"],"RIGHT")

    def test_invalid(self):
        for bad in (nan,-inf,0.,9.):
            with self.assertRaises(ValueError):
                Preview().accept(scan(front=bad))

    def test_recovery(self):
        p = Preview()
        self.assertEqual(p.accept(scan(front=.2))["action"],"STOP")
        self.assertEqual(p.accept(scan(20_000_000,.2))["state"],"pivot")

    def test_timing(self):
        p = Preview()
        p.accept(scan())
        self.assertIsNone(p.accept(scan()))
        self.assertEqual(p.accept(scan(200_000_000))["frames"],10)
        self.assertTrue(p.accept(scan(800_000_000))["reset"])
        self.assertTrue(p.accept(scan())["reset"])

    def test_empty(self):
        self.assertEqual(Preview().accept(scan(front=inf))["action"],"STRAIGHT")

    def test_listener(self):
        class Node:
            def create_subscription(self, typ, topic, callback, qos):
                self.topic, self.callback = topic, callback
        node, stream = Node(), io.StringIO()
        times = iter([0,200_000_000,400_000_000])
        collect(node, lambda n,timeout_sec: n.callback(scan(next(times))),
                object,None,stream,3)
        self.assertEqual(node.topic,"/scan")
        rows = list(csv.DictReader(io.StringIO(stream.getvalue())))
        self.assertEqual([r["action"] for r in rows],["LEFT"]*3)
