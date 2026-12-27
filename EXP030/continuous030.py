"""Continuous EXP004 wheel requests in an isolated two-box Gazebo scene."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'EXP006H'))
from drive import g, validate_scene, origin, relative
from dodge import Abort, stamp, pose, check_graph, check_fresh
from observe import sectors
from EXP004.controller import Controller
from EXP002.robot import DT, TRACK


def graph(node, driving=False):
    check_graph(node)
    for topic in ('/scan', '/odom', '/clock'):
        pubs = node.get_publishers_info_by_topic(topic)
        if len(pubs) != 1 or pubs[0].node_name != 'ros_gz_bridge':
            raise Abort('Expected one Gazebo bridge on '+topic)
    if len(node.get_publishers_info_by_topic('/cmd_vel')) != int(driving):
        raise Abort('Unexpected command publisher count')


def ranges(scan):
    if (len(scan.ranges) != 360 or not .11 <= scan.range_min <= .13
            or not 3.49 <= scan.range_max <= 3.51
            or not abs(scan.angle_increment*359-2*math.pi) < .02
            or not math.isfinite(scan.angle_min)):
        raise Abort('Unexpected scan geometry')
    if any(r != math.inf and not scan.range_min <= r <= scan.range_max
           for r in scan.ranges):
        raise Abort('Invalid beam')
    near = min(scan.range_max, min(scan.ranges))
    if near <= .25:
        raise Abort('Raw range stop at %.3f m' % near)
    return sectors(scan), near


def twist(wheels):
    left, right = wheels
    if not all(map(math.isfinite, wheels)):
        raise Abort('Invalid wheels')
    v, w = (left+right)/2, (right-left)/TRACK
    scale = max(1., abs(v)/.08, abs(w)/.40)
    return v/scale, w/scale


def packet(data):
    od, ot = data['odom']
    scan, st = data['scan']
    t, s = stamp(od), stamp(scan)
    check_fresh(time.monotonic(), ot, st, s-t)
    xyz = pose(od)
    u = od.twist.twist
    if not all(map(math.isfinite, (*xyz,t,s,u.linear.x,u.angular.z))):
        raise Abort('Nonfinite state')
    if abs(u.linear.x) > .13 or abs(u.angular.z) > .60:
        raise Abort('Speed limit')
    z, near = ranges(scan)
    return t, s, xyz, z, near, u


def preflight(node, spin, data):
    validate_scene(node)
    origin()
    flank = g.pose_of('d_flank')
    if not (1.4 < math.hypot(*flank[:2]) < 3.1 and abs(flank[2]-.25)<.01):
        raise Abort('Check flank pose')
    graph(node)
    data.clear()
    end = time.monotonic()+20
    seen = set()
    while time.monotonic() < end:
        spin(node, timeout_sec=.05)
        if len(data)<2:
            continue
        t,s,xyz,z,near,u = packet(data)
        if abs(u.linear.x)>.005 or abs(u.angular.z)>.01:
            raise Abort('Moving start')
        if not .56 <= z[1] <= .73 or near < .48:
            raise Abort('Check front box and clearance')
        seen.add(s)
        if len(seen)==5:
            print('Ready | five stationary scans | L/F/R',z,'| flank',flank[:2])
            return xyz, flank
    raise Abort('No five fresh scans')


def run(node, spin, data, start, msg, rows):
    pub = node.create_publisher(msg, '/cmd_vel', 1)
    def send(v=0., w=0.):
        m = msg()
        m.header.stamp = node.get_clock().now().to_msg()
        m.twist.linear.x, m.twist.angular.z = v,w
        pub.publish(m)
    try:
        brain = Controller()
        wall = time.monotonic()
        last = first = previous_scan = None
        held = None
        while time.monotonic()-wall < 120:
            spin(node, timeout_sec=.04)
            t,s,xyz,z,near,u = packet(data)
            if last is None and not pub.get_subscription_count():
                if time.monotonic()-wall > 3:
                    raise Abort('Bridge discovery timeout')
                continue
            graph(node, True)
            if pub.get_subscription_count()!=1:
                raise Abort('Command bridge disconnected')
            x,y,yaw = relative(start,xyz)
            if abs(y)>1.5 or x<-.20 or x>1.35:
                raise Abort('Travel bound')
            if last is None:
                if s > t+1e-6:
                    continue
                if abs(u.linear.x)>.005 or abs(u.angular.z)>.01:
                    raise Abort('Moving start')
                first, last, previous_scan = t, t-DT, s
                held = z
            if t < last-1e-6 or s<previous_scan or t-last>.100001:
                raise Abort('Timestamp reversal or odometry gap')
            if t-first >= 25:
                return 'TIMEOUT'
            if x>=1.25:
                return 'FINISH'
            if t-last < DT-1e-6:
                continue
            # Integrate missed ticks with the preceding observation only.
            while t-last >= DT-1e-6:
                last += DT
                if s <= last+1e-6:
                    held = z
                    previous_scan = s
                wheels,ticks,spikes = brain.step(held)
                v,w = twist(wheels)
                row = dict(t=round(last-first,6),odom_stamp=t,scan_stamp=previous_scan,
                           x=x,y=y,yaw=yaw,nearest_m=near,left=held[0],front=held[1],
                           right=held[2],left_tick=ticks[0],front_tick=ticks[1],
                           right_tick=ticks[2],left_spikes=len(spikes[0]),
                           right_spikes=len(spikes[1]),vl=wheels[0],vr=wheels[1],
                           v=v,w=w,sent=False)
                rows.append(row)
            check_fresh(time.monotonic(), data['odom'][1], data['scan'][1],s-t)
            send(v,w)
            row['sent']=True
            if (len(rows)-1)%50==0:
                print('t=%.2f x=%.2f y=%.2f v=%.3f w=%.3f nearest=%.2f' %
                      (last-first,x,y,v,w,near),flush=True)
        raise Abort('Wall timeout')
    finally:
        try:
            for _ in range(5):
                send()
                time.sleep(.04)
        finally:
            node.destroy_publisher(pub)


def save(folder, rows, status, flank):
    if rows:
        with (folder/'trajectory.csv').open('w', newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    info=dict(status=status,flank=flank,ticks=len(rows),input_events=3*len(rows),
              motor_spikes=sum(r['left_spikes']+r['right_spikes'] for r in rows),
              commands=sum(r['sent'] for r in rows),contact='unmeasured')
    (folder/'summary.json').write_text(json.dumps(info,indent=2))
    print(info)


def main():
    parser=argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check',action='store_true')
    group.add_argument('--gazebo-drive',action='store_true')
    args=parser.parse_args()
    import rclpy
    from rclpy.signals import SignalHandlerOptions
    from rclpy.qos import qos_profile_sensor_data
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import LaserScan
    from geometry_msgs.msg import TwistStamped
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node=rclpy.create_node('exp030_continuous')
    data={}
    def receive(key,m):
        if key not in data or stamp(m)!=stamp(data[key][0]):
            data[key]=(m,time.monotonic())
    try:
        for key,kind in [('odom',Odometry),('scan',LaserScan)]:
            node.create_subscription(kind,'/'+key,lambda m,k=key:receive(k,m),qos_profile_sensor_data)
        start,flank=preflight(node,rclpy.spin_once,data)
        if args.check:
            print('Read only. No commands sent.')
            return
        folder=HERE/'results'/str(time.time_ns())
        folder.mkdir(parents=True)
        print('Gazebo only | Ctrl+C to stop |',folder,flush=True)
        rows=[]
        status='INTERRUPTED'
        try:
            status=run(node,rclpy.spin_once,data,start,TwistStamped,rows)
        except Exception as e:
            status=str(e)
            raise
        finally:
            save(folder,rows,status,flank)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__=='__main__':
    try:
        main()
    except (Abort,ValueError) as e:
        raise SystemExit('Stopped: '+str(e))
