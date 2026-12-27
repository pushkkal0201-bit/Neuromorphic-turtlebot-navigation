import math
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock,patch

import continuous030 as c


def scan():
    return NS(angle_min=0.,angle_increment=6.28/359,range_min=.12,
              range_max=3.5,ranges=[.65]*10+[math.inf]*340+[.65]*10)


class ContinuousTests(unittest.TestCase):
    def test_wrap(self):
        self.assertEqual(c.ranges(scan()),((3.5,.65,3.5),.65))

    def test_invalid(self):
        for x in [float('nan'),-math.inf,0.,3.6,.25]:
            s=scan()
            s.ranges[180]=x
            with self.assertRaises(c.Abort):
                c.ranges(s)

    def test_mirrored_preview(self):
        from preview030 import preview
        for sign in (1,-1):
            status,t,(x,y,_),d=preview(sign)
            self.assertEqual(status,"Travel bound")
            self.assertLess(sign*y,-1.5)
            self.assertLess(x,1.25)
            self.assertGreater(d,.25)

    def test_geometry(self):
        s=scan()
        s.ranges.pop()
        with self.assertRaises(c.Abort):
            c.ranges(s)

    def test_scale(self):
        for a,b in [(.30,.30),(-.13,.3),(.3,-.13),(-.13,-.13)]:
            v,w=c.twist((a,b))
            self.assertLessEqual(abs(v),.080001)
            self.assertLessEqual(abs(w),.400001)
            self.assertAlmostEqual(v*(b-a),w*c.TRACK*(a+b)/2)

    def test_neural_direction(self):
        for z,sign in [((.2,3.,3.),-1),((3.,3.,.2),1)]:
            brain=c.Controller()
            self.assertGreater(c.twist(brain.step(z)[0])[1]*sign,0)

    def test_stale(self):
        with self.assertRaises(c.Abort):
            c.check_fresh(5,5,1,0)

    def test_graph(self):
        node=Mock()
        bridge=NS(node_name='ros_gz_bridge',topic_type='geometry_msgs/msg/TwistStamped')
        node.get_subscriptions_info_by_topic.return_value=[bridge]
        node.get_publishers_info_by_topic.side_effect=lambda k: [] if k=='/cmd_vel' else [bridge]
        c.graph(node)
        with self.assertRaises(c.Abort):
            c.graph(node, True)

    def simulate(self,end):
        node=Mock()
        pub=node.create_publisher.return_value
        pub.get_subscription_count.return_value=1
        sent=[]
        pub.publish.side_effect=lambda m:sent.append((m.twist.linear.x,m.twist.angular.z))
        rows=[]
        packets=[]
        for i in range(41):
            t=i*.02
            s=(i//10)*.2
            z=(3.5,.65,3.5) if i<20 else (3.5,3.5,3.5)
            packets.append((t,s,(0,0,0),z,.65,NS(linear=NS(x=0),angular=NS(z=0))))
        if end=='finish':
            packets.append((.82,.8,(1.25,0,0),z,.65,None))
        elif end=='gap':
            packets.append((1.,.8,(0,0,0),z,.65,None))
        else:
            packets.append(KeyboardInterrupt())
        now=c.time.monotonic()
        data=dict(scan=(None,now),odom=(None,now))
        with patch.object(c,'packet',side_effect=packets),patch.object(c,'graph'),patch.object(c.time,'sleep'):
            try:
                result=c.run(node,Mock(),data,(0,0,0),Mock,rows)
            finally:
                self.assertEqual(sent[-5:],[(0.,0.)]*5)
                node.destroy_publisher.assert_called_once_with(pub)
        return result,rows,sent

    def test_continuous(self):
        result,rows,sent=self.simulate('finish')
        self.assertEqual(result,'FINISH')
        self.assertEqual(len(rows),41)
        original=c.Controller()
        for i,r in enumerate(rows):
            z=(3.5,.65,3.5) if i<20 else (3.5,3.5,3.5)
            wheels,ticks,spikes=original.step(z)
            self.assertEqual((r['vl'],r['vr']),wheels)
            self.assertEqual(sent[i],c.twist(wheels))
        self.assertNotEqual(sent[0],sent[40])
        with tempfile.TemporaryDirectory() as d:
            c.save(Path(d),rows,result,(1,1))
            self.assertEqual(len((Path(d)/'trajectory.csv').read_text().splitlines()),42)
            from verify030 import verify
            verify(Path(d))
            p=Path(d)/"trajectory.csv"
            p.write_text(p.read_text().replace("0.08,", "0.07,", 1))
            with self.assertRaises(ValueError):
                verify(Path(d))

    def test_interrupt(self):
        with self.assertRaises(KeyboardInterrupt):
            self.simulate('interrupt')

    def test_gap(self):
        with self.assertRaises(c.Abort):
            self.simulate('gap')


if __name__=='__main__':
    unittest.main()
