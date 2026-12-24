import math
import unittest
from types import SimpleNamespace as Obj
import dodge as d


def laser(k=0, front=.65, side=3.5):
    ns = k*200000000
    values = [math.inf]*360
    for j in range(-12,13):
        values[j] = front
        values[45+j] = side
    return Obj(header=Obj(stamp=Obj(sec=ns//10**9,nanosec=ns%10**9)),
               angle_min=0., angle_increment=math.pi/180,range_min=.12,
               range_max=3.5,ranges=values)


def box_scan(k,x,y,yaw):
    msg = laser(k)
    sx,sy = x-.052*math.cos(yaw), y-.052*math.sin(yaw)
    for j in range(360):
        a = yaw+math.radians(j)
        low,high = 0.,3.5
        for p,v,l,h in [(sx,math.cos(a),.8,1.2),(sy,math.sin(a),-.2,.2)]:
            if abs(v)<1e-9:
                if not l<=p<=h:
                    high = -1.
            else:
                t,u = sorted(((l-p)/v,(h-p)/v))
                low,high = max(low,t),min(high,u)
        msg.ranges[j] = low if low<=high else math.inf
    return msg


class DodgeTest(unittest.TestCase):
    def test_box(self):
        trial = d.Trial()
        x,y,yaw = .20035,0.,0.
        for k in range(125):
            row = trial.update(box_scan(k,x,y,yaw),(x,y,yaw))
            gap = math.hypot(max(.8-x,x-1.2,0),max(abs(y)-.2,0))
            self.assertGreater(gap,.15)
            v,w = row["linear"],row["angular"]
            if row["phase"]=="FINISH":
                self.assertEqual((v,w),(0.,0.))
                self.assertGreaterEqual(x,1.45)
                return
            x += .2*v*math.cos(yaw)
            y += .2*v*math.sin(yaw)
            yaw += .2*w
        self.fail("Never finished")

    def test_right(self):
        self.assertLess(d.Trial().update(laser(side=1.5),(.2,0,0))["angular"],0)

    def test_start(self):
        for x in (0.,.6):
            with self.assertRaises(d.Abort):
                d.Trial().update(laser(),(x,0,0))
        with self.assertRaises(d.Abort):
            d.Trial().update(laser(front=math.inf),(.2,0,0))

    def test_bad_data(self):
        for v in (.15,0.,math.nan,-math.inf):
            msg = laser()
            msg.ranges[200] = v
            with self.assertRaises(d.Abort):
                d.Trial().update(msg,(.2,0,0))

    def test_stale(self):
        with self.assertRaises(d.Abort):
            d.check_fresh(4,3.9,1,0)
        t = d.Trial()
        t.update(laser(),(.2,0,0))
        with self.assertRaises(d.Abort):
            t.update(laser(4),(.2,0,0))

    def test_blocked_after_turn(self):
        t = d.Trial()
        t.update(laser(),(.2,0,0))
        t.update(laser(1),(.2,0,.8))
        with self.assertRaises(d.Abort):
            t.update(laser(2),(.2,0,.8))

    def test_graph(self):
        with self.assertRaises(d.Abort):
            d.check_models(" - burger")
        with self.assertRaises(d.Abort):
            d.check_graph(Obj(get_subscriptions_info_by_topic=lambda _:[]))
