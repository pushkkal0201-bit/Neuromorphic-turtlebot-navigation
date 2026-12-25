"""EXP-006H. One bounded trial in the isolated EXP006G Gazebo scene."""
import argparse
import csv
import json
from math import cos, sin, atan2, hypot, isfinite
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"EXP006G"))
import sweep as g
from coverage_study import choose, encoding, b
from dodge import Abort, check_fresh, check_graph, pose, stamp


def relative(start,current):
    x,y,a = current
    u,v,h = start
    return ((x-u)*cos(h)+(y-v)*sin(h), (y-v)*cos(h)-(x-u)*sin(h),
            atan2(sin(a-h),cos(a-h)))


def correction(values):
    # Adaptive latency code with a physical 0.50 m side trigger.
    span = 2. if all(v==3.5 or v-.15<=2 for v in values) else encoding.FULL
    ticks = [190 if v==3.5 else 10+round(179*max(0.,v-.15)/span) for v in values]
    left,right = min(ticks[1::2]),min(ticks[2::2])
    limit = 10+round(179*.35/span)
    spikes = [len(encoding.Motor().step([(t,16.)] if t<=limit else []))
              for t in (right,left)]
    return left,right,spikes


class Trial:
    def __init__(self,angle,n):
        if angle not in g.ANGLES or n not in (3,7):
            raise ValueError("Unsupported trial")
        self.angle,self.n = angle,n
        self.phase = "ARM"
        self.start = self.last = None
        self.sign = 0
        self.boxes = ((.8,0.),g.target(angle)[:2])

    def step(self,msg,xyz):
        x,y,h = xyz
        t = stamp(msg)
        if not all(map(isfinite,(*xyz,t))) or not -.10<=x<=1.5 or abs(y)>1.85 or abs(h)>1.15:
            raise Abort("Outside pose limits")
        if self.last is not None and not 0<t-self.last<=.500001:
            raise Abort("Scan clock discontinuity")
        self.last = t
        if self.start is None:
            self.start = t
        if t-self.start>25:
            raise Abort("Simulation time limit")
        values,checks = g.sectors(msg)
        values = values[:self.n]
        front = values[0]
        nearest = min(3.5,min(msg.ranges))
        gap = b.clearance(xyz,self.boxes)
        v = w = 0.
        left = right = None
        spikes = [0,0]
        events = 0
        if gap<=0:
            self.phase = "OVERLAP_PROXY"
        elif nearest<.20 or gap<.06:
            self.phase = "CLOSE_STOP"
        elif self.phase=="ARM":
            if hypot(x,y)>.04 or abs(h)>.05 or not g.aligned(checks,self.angle):
                raise Abort("Initial pose or flank mismatch")
            d = choose(values)
            left,right = d["left_tick"],d["right_tick"]
            events = self.n
            self.sign = 1 if d["turn"]=="LEFT" else -1
            spikes[0 if self.sign==1 else 1] = d["motor_spikes"]
            self.phase = "TURN"
        if self.phase=="TURN":
            if self.sign*h<-.10 or t-self.start>6:
                raise Abort("Turn failed")
            if self.sign*h<.77:
                w = .4*self.sign
            else:
                self.phase = "SETTLE"
        elif self.phase in ("SETTLE","PASS"):
            if not .65<=h*self.sign<=1.08 or front<.8:
                self.phase = "BLOCKED"
            elif x>=1.25:
                self.phase = "FINISH"
            else:
                self.phase = "PASS"
                left,right,spikes = correction(values)
                events = self.n
                v = .10
                w = max(-.20,min(.20,.9*(.80*self.sign-h)+.12*(spikes[0]-spikes[1])))
        return dict(t_s=round(t-self.start,5),x=x,y=y,yaw=h,phase=self.phase,
                    turn={0:"NONE",1:"LEFT",-1:"RIGHT"}[self.sign],front_m=front,
                    nearest_m=nearest,gap_proxy_m=gap,left_tick=left,right_tick=right,
                    inputs=events,left_spikes=spikes[0],right_spikes=spikes[1],
                    linear=v,angular=w)


TERMINAL = {"FINISH","BLOCKED","CLOSE_STOP","OVERLAP_PROXY"}


def validate_scene(node):
    g.check_scene(g.gz("model","--list"),False)
    if not g.np.allclose(g.pose_of("d_front"),(.8,0,.25,0,0,0),atol=.005):
        raise Abort("Unexpected front box")
    check_graph(node)
    for name in ("/scan","/odom"):
        endpoints = node.get_publishers_info_by_topic(name)
        if len(endpoints)!=1 or endpoints[0].node_name!="ros_gz_bridge":
            raise Abort(f"Expected one Gazebo bridge on {name}")


def origin():
    x,y,z,_,_,h = g.pose_of("burger")
    if hypot(x,y)>.04 or abs(h)>.05 or abs(z-.01)>.025:
        raise Abort("Burger away from start. Inspect scene before --reset-scene")


def report(folder,trial,rows,result):
    info = dict(angle=trial.angle,sectors=trial.n,result=result,boxes=trial.boxes,
                initial_turn=rows[0]["turn"] if rows else None, samples=len(rows),min_gap_proxy_m=min((r["gap_proxy_m"] for r in rows),default=None),
                input_events=sum(r["inputs"] for r in rows),
                motor_spikes=sum(r["left_spikes"]+r["right_spikes"] for r in rows))
    (folder/"summary.json").write_text(json.dumps(info,indent=2))
    print(json.dumps(info),flush=True)
    if rows:
        template = (HERE/"replay.html.in").read_text(encoding="utf-8")
        (folder/"replay.html").write_text(template.replace("__DATA__",json.dumps([trial.boxes,rows])),encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--gazebo-drive",action="store_true")
    mode.add_argument("--reset-scene",action="store_true")
    mode.add_argument("--check",action="store_true")
    p.add_argument("--angle",type=int,choices=g.ANGLES,default=30)
    p.add_argument("--sectors",type=int,choices=(3,7),default=7)
    args = p.parse_args()
    import rclpy
    from rclpy.signals import SignalHandlerOptions
    from rclpy.qos import qos_profile_sensor_data
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import LaserScan
    from geometry_msgs.msg import TwistStamped
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = rclpy.create_node("exp006h_drive")
    data = {}
    def receive(key,msg):
        data[key] = msg,time.monotonic()
    node.create_subscription(Odometry,"/odom",lambda m:receive("odom",m),qos_profile_sensor_data)
    node.create_subscription(LaserScan,"/scan",lambda m:receive("scan",m),qos_profile_sensor_data)
    pub = None
    def send(v=0.,w=0.):
        m = TwistStamped()
        m.header.stamp = node.get_clock().now().to_msg()
        m.twist.linear.x,m.twist.angular.z = v,w
        pub.publish(m)

    def stationary(angle=None):
        data.clear()
        end = time.monotonic()+25
        count,last = 0,-1
        while time.monotonic()<end:
            rclpy.spin_once(node,timeout_sec=.05)
            if len(data)<2:
                continue
            odom,ot = data["odom"]
            scan,st = data["scan"]
            if stamp(scan)<=last or abs(stamp(scan)-stamp(odom))>.45 or time.monotonic()-min(ot,st)>1.5:
                continue
            last = stamp(scan)
            twist = odom.twist.twist
            if not (abs(twist.linear.x)<.01 and abs(twist.angular.z)<.03):
                raise Abort("Robot moving")
            values,checks = g.sectors(scan)
            if angle is not None and not g.aligned(checks,angle):
                count = 0
                continue
            count += 1
            if count>=4:
                check_graph(node)
                return pose(odom),values
        raise Abort("Stationary sensor check timed out")

    try:
        stationary()
        validate_scene(node)
        if args.reset_scene:
            result = g.gz("service","-s","/world/default/set_pose","--reqtype","gz.msgs.Pose",
                          "--reptype","gz.msgs.Boolean","--timeout","5000","--req",
                          'name:"burger" position:{x:0,y:0,z:0.01} orientation:{w:1}')
            if "data: true" not in result:
                raise Abort("Reset failed")
            time.sleep(1)
            stationary()
            origin()
            print("Burger reset verified. No drive command sent.")
            return
        origin()
        _,values = stationary()
        choose(values[:args.sectors])
        if args.check:
            print("Stationary scene ready. Front range",round(values[0],3),"m")
            return
        old = g.pose_of("d_flank")
        if any(old[3:]):
            raise Abort("Expected axis-aligned flank")
        folder = HERE/"results"/str(time.time_ns())
        folder.mkdir(parents=True)
        (folder/"original_flank.json").write_text(json.dumps(old))
        print("Trial folder",folder,"| Ctrl+C to stop",flush=True)
        trial = Trial(args.angle,args.sectors)
        rows = []
        result = "INTERRUPTED"
        try:
            g.place(g.target(args.angle))
            origin()
            start,_ = stationary(args.angle)
            pub = node.create_publisher(TwistStamped,"/cmd_vel",1)
            begin = time.monotonic()
            last = stamp(data["scan"][0])
            with (folder/"trajectory.csv").open("w",newline="") as out:
                while True:
                    rclpy.spin_once(node,timeout_sec=.05)
                    now = time.monotonic()
                    if now-begin>150:
                        raise Abort("Wall time limit")
                    scan,st = data["scan"]
                    odom,ot = data["odom"]
                    timing = check_fresh(now,ot,st,stamp(scan)-stamp(odom))
                    if pub.get_subscription_count()!=1:
                        if rows or now-begin>10:
                            raise Abort("Bridge disconnected")
                        continue
                    if stamp(scan)==last:
                        continue
                    last = stamp(scan)
                    check_graph(node)
                    row = trial.step(scan,relative(start,pose(odom)))
                    row.update(timing)
                    send(row["linear"],row["angular"])
                    if not rows:
                        writer = csv.DictWriter(out,fieldnames=list(row))
                        writer.writeheader()
                    writer.writerow(row)
                    out.flush()
                    if not rows or rows[-1]["phase"]!=row["phase"] or len(rows)%10==0:
                        print("{phase} {turn} x={x:.2f} y={y:.2f} front={front_m:.2f}".format(**row),flush=True)
                    rows.append(row)
                    if trial.phase in TERMINAL:
                        result = trial.phase
                        break
        except Exception as exc:
            result = str(exc)
            raise
        finally:
            if pub is not None:
                for _ in range(5):
                    send()
                    time.sleep(.06)
            report(folder,trial,rows,result)
            print("Flank left in test position for inspection.",flush=True)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__=="__main__":
    try:
        main()
    except (Abort,ValueError,KeyboardInterrupt) as exc:
        sys.exit(f"Stopped: {exc or 'interrupted'}")
