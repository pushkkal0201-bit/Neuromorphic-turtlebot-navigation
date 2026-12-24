from contextlib import redirect_stdout
from io import StringIO
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace as Obj
from timing import monitor
from dodge import check_fresh, Abort


class TimingTests(unittest.TestCase):
    def test_boundaries(self):
        for skew in (-.45,.45):
            self.assertFalse(check_fresh(2,.5,.5,skew)["flags"])

    def test_limits(self):
        for o,s,k,reason in [(0,2,0,"odom_age"),(2,0,0,"scan_age"),
                             (2,2,-.46,"stamp_skew"),(2,2,.46,"stamp_skew"),
                             (0,0,.5,r"odom_age\+scan_age\+stamp_skew")]:
            with self.assertRaisesRegex(Abort,reason):
                check_fresh(2,o,s,k)

    def test_simultaneous(self):
        now = [0.]
        def spin(node,timeout_sec):
            now[0]+=.1
            node.samples["odom"]=(Obj(header=Obj(stamp=Obj(sec=1,nanosec=0))),now[0])
        node = Obj(samples={"scan":(Obj(header=Obj(stamp=Obj(sec=1,nanosec=0))),0.)})
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            self.assertIn("scan_age",monitor(node,spin,Path(tmp)/"test.csv",2,lambda:now[0]))
