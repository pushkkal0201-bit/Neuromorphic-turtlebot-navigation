"""One bounded Gazebo-only left overtake. No commands unless --gazebo-drive."""
import argparse
import json
import math
from pathlib import Path
import sys
import time
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / name) for name in ("EXP025", "EXP006H")]
import crossing025 as c
from stream025 import Stream, replay
import drive as h
from dodge import Abort, check_fresh, pose, stamp

s = c.s
END = {"FINISH", "STOP"}


class Trial:
    def __init__(self):
        self.stream = Stream()
        self.timing = {}
        self.phase = "WAIT"
        self.frames = []
        self.rows = []
        self.rear = self.clear = 0
        self.spike = self.front = self.middle = False
        self.turn_at = self.pass_at = None

    def step(self, t, ranges, xyz, velocity):
        if self.phase in END:
            raise Abort("Trial already stopped")
        x,y,yaw = xyz
        if not all(map(math.isfinite, (t,x,y,yaw,velocity))) or not (
                -.03 <= x <= .32 and abs(y) <= .22 and -.98 <= yaw <= .12 and abs(velocity) < .12):
            raise Abort("Odometry outside trial bounds")
        if self.rows and abs(t-self.rows[-1]["stamp"]-.2) > 1e-5:
            raise Abort("Expected uninterrupted 5 Hz simulation time")
        if len(self.rows) >= 130:
            raise Abort("26 s simulation limit")
        z = np.asarray(ranges,float)
        if z.shape != (360,) or not np.all(np.isposinf(z) | ((z >= .119999) & (z <= 3.5))):
            raise Abort("Invalid scan")
        if not np.any(z < 1.1):
            raise Abort("Lost scene returns")
        if self.phase == "WAIT" and (abs(velocity) >= .005 or math.hypot(x,y) > .005 or abs(yaw) > .02):
            raise Abort("Burger moved before trial")
        self.frames.append(z.copy())
        spikes, pair = self.stream.step(z)
        spike = int(spikes[c.SIDE].sum())
        nearest = float(z.min())
        side = c.SIDE & (z < .45)
        bearing = float(np.median(np.degrees(s.ANGLES[side]))) if side.any() else None
        v = w = 0.
        reason = ""
        if nearest < .15 or (nearest <= .25 and self.phase != "HOLD" and self.phase != "CREEP"):
            self.phase, reason = "STOP", "range interlock"
        elif self.phase == "WAIT":
            self.rear = self.rear+1 if bearing is not None and bearing>120 else 0
            if self.rear >= 2:
                self.phase = "CREEP"
            elif len(self.rows) >= 45:
                self.phase, reason = "STOP", "no approaching panel"
        if self.phase == "CREEP":
            if nearest <= .25:
                self.phase = "HOLD"
            elif bearing is None or x >= .11 or abs(yaw) > .07:
                self.phase, reason = "STOP", "track lost or approach limit"
            else:
                v = .02
        if self.phase == "HOLD":
            if bearing is not None and 65 <= bearing <= 115:
                self.middle = True
                self.spike |= bool(spike)
            if self.middle and bearing is not None and bearing < 60 and abs(velocity)<.005:
                self.front = True
            self.clear = self.clear+1 if self.front and nearest > .36 and abs(velocity)<.005 else 0
            if self.clear >= 3:
                if self.spike and x > .012:
                    self.phase, self.turn_at = "TURN", t
                else:
                    self.phase, reason = "STOP", "missing neural confirmation or forward motion"
        elif self.phase == "TURN":
            if nearest < .30 or t-self.turn_at > 4:
                self.phase, reason = "STOP", "turn blocked or timed out"
            elif yaw <= -.68:
                self.phase = "SETTLE"
            else:
                w = -.32
        elif self.phase == "SETTLE":
            if nearest < .30 or not -.9 <= yaw <= -.65:
                self.phase, reason = "STOP", "turn check failed"
            else:
                self.phase, self.pass_at = "EXIT", (x,y,t)
        elif self.phase == "EXIT":
            px,py,start = self.pass_at
            if nearest < .30 or not -.95 <= yaw <= -.6 or t-start > 5:
                self.phase, reason = "STOP", "exit blocked or timed out"
            elif math.hypot(x-px,y-py) >= .14:
                self.phase = "FINISH"
            else:
                v = .045
        row = dict(stamp=t,phase=self.phase,x=x,y=y,yaw=yaw,speed=velocity,nearest_m=nearest,
                   gap_proxy_m=nearest-.15,bearing_deg=bearing,raw_side=int((z[c.SIDE]<.20).any()),
                   approach_spikes=spike,pair_events=int(pair[c.SIDE].sum()),linear=v,angular=w,reason=reason)
        self.rows.append(row)
        return row


def report(folder,trial,status):
    rows = trial.rows
    def first(key):
        return next((a["stamp"] for a in rows if a[key]),None)
    raw = first("raw_side")
    def delay(key):
        t = first(key)
        return round(1000*(t-raw)) if raw is not None and t is not None else None
    brake = next((a["stamp"] for a in rows if a["phase"]=="HOLD"),None)
    stopped = next((a["stamp"] for a in rows if brake is not None and
                    a["stamp"]>brake and abs(a["speed"])<.005),None)
    summary = dict(status=status,last_timing=trial.timing,scans=len(rows),minimum_gap_proxy_m=min(
        (a["gap_proxy_m"] for a in rows),default=None), approach_ms=delay("approach_spikes"),
        pair_ms=delay("pair_events"),brake_to_still_ms=round((stopped-brake)*1000)
        if stopped is not None else None)
    (folder/"summary.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary),flush=True)
    if rows:
        c.r.io.save(folder/"trajectory.csv",rows)
        np.savez_compressed(folder/"scans.npz",ranges=np.stack(trial.frames[:len(rows)]))
        points = " ".join(f'{100+1200*a["x"]:.1f},{170-1200*a["y"]:.1f}' for a in rows)
        dots = "".join(f'<circle cx="{100+1200*a["x"]}" cy="{170-1200*a["y"]}" r="5" fill="#d05928"/>'
                       for i,a in enumerate(rows) if not i or a["phase"]!=rows[i-1]["phase"])
        (folder/"path.svg").write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 480">
<rect width="560" height="480" fill="#f3f7fa"/>
<g font-family="sans-serif" fill="#16374c"><text x="32" y="40" font-size="22">EXP-025B · Burger odometry</text>
<text x="32" y="68">Forward →   ·   Left ↑   ·   Orange dots mark phase changes</text>
<path d="M40 170H520 M100 90V420" stroke="#cad7df"/>
<polyline points="{points}" fill="none" stroke="#087c78" stroke-width="4"/>{dots}
<path d="M40 440h120" stroke="#16374c" stroke-width="3"/><text x="175" y="446">10 cm</text></g></svg>""")


def graph(node):
    h.check_graph(node)
    for topic in ("/scan","/odom","/clock"):
        endpoints = node.get_publishers_info_by_topic(topic)
        if len(endpoints)!=1 or endpoints[0].node_name!="ros_gz_bridge":
            raise Abort("Expected one Gazebo bridge on "+topic)


def watchdog(elapsed, gap, active):
    if elapsed > 150:
        raise Abort(f"Trial wall limit: {elapsed:.3f}s > 150s")
    if not active and gap > 8:
        raise Abort(f"Startup timeout: {gap:.3f}s > 8s")
    if active and gap > 1.5:
        raise Abort(f"Scan progress timeout: {gap:.3f}s > 1.5s")


def drive(node,spin,data,start,trial,TwistStamped):
    pub = node.create_publisher(TwistStamped,"/cmd_vel",1)
    def send(v=0.,w=0.):
        msg = TwistStamped()
        msg.header.stamp = node.get_clock().now().to_msg()
        msg.twist.linear.x, msg.twist.angular.z = v,w
        pub.publish(msg)
    try:
        data.clear()
        begin = progress = time.monotonic()
        last = None
        while True:
            before_spin = time.monotonic()
            spin(node,timeout_sec=.04)
            now = time.monotonic()
            trial.timing = dict(elapsed_s=now-begin, since_step_s=now-progress,
                                spin_s=now-before_spin, last_processed_stamp=last)
            for key,(msg,received) in data.items():
                trial.timing[key+"_age_s"] = now-received
                trial.timing[key+"_stamp"] = stamp(msg)
            watchdog(now-begin, now-progress, bool(trial.rows))
            if len(data)<2 or now-begin < .6:
                continue
            if pub.get_subscription_count()!=1:
                if trial.rows:
                    raise Abort("Bridge disconnected")
                continue
            scan,st = data["scan"]
            odom,ot = data["odom"]
            ts = stamp(scan)
            check_fresh(now,ot,st,ts-stamp(odom))
            if ts == last:
                continue
            graph(node)
            s.g.sectors(scan)
            if abs(scan.angle_min)>1e-5:
                raise Abort("Wrong scan orientation")
            xyz = h.relative(start,pose(odom))
            twist = odom.twist.twist
            if not abs(twist.angular.z)<.55:
                raise Abort("Unexpected rotation")
            row = trial.step(ts,scan.ranges,xyz,twist.linear.x)
            row.update(elapsed_s=now-begin, scan_progress_s=now-progress,
                       scan_age_s=now-st, odom_age_s=now-ot, skew_s=ts-stamp(odom),
                       decision_ms=1000*(time.monotonic()-now), published=False)
            trial.timing["decision_ms"] = row["decision_ms"]
            if row["linear"] or row["angular"]:
                check_fresh(time.monotonic(),ot,st,ts-stamp(odom))
                if time.monotonic()-now > .25:
                    raise Abort("Decision processing too slow")
            send(row["linear"],row["angular"])
            row["published"] = True
            progress,last = now,ts
            if len(trial.rows)==1 or row["phase"]!=trial.rows[-2]["phase"]:
                print("{phase} x={x:.3f} y={y:.3f} nearest={nearest_m:.3f} {reason}".format(**row),flush=True)
            if row["phase"] in END:
                return row["phase"]+" "+row["reason"]
    finally:
        for _ in range(5):
            send()
            time.sleep(.06)
        node.destroy_publisher(pub)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check",action="store_true")
    group.add_argument("--gazebo-drive",action="store_true")
    group.add_argument("--replay",type=Path,metavar="SCANS_NPZ")
    args = parser.parse_args()
    if args.replay:
        replay(args.replay)
        return
    import rclpy
    from rclpy.signals import SignalHandlerOptions
    from rclpy.qos import qos_profile_sensor_data
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import LaserScan
    from geometry_msgs.msg import TwistStamped
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = rclpy.create_node("exp025b_yield")
    data = {}
    def receive(k,msg):
        data[k] = msg,time.monotonic()
    try:
        node.create_subscription(Odometry,"/odom",lambda msg:receive("odom",msg),qos_profile_sensor_data)
        node.create_subscription(LaserScan,"/scan",lambda msg:receive("scan",msg),qos_profile_sensor_data)
        c.run(node,rclpy.spin_once,data,False)
        graph(node)
        robot = s.retry_read(s.g.pose_of,"burger")
        if not np.allclose(robot,(0,0,.01,0,0,0),atol=.025,rtol=0):
            raise Abort("Wrong start pose")
        frames = s.capture(node,rclpy.spin_once,data,5)
        s.ready(frames)
        if min(min(z) for _,z in frames)<.48:
            raise Abort("Insufficient starting range")
        start = pose(data["odom"][0])
        if args.check:
            print("EXP-025B checks passed. No commands sent.")
            return
        folder = HERE/"results"/str(time.time_ns())
        folder.mkdir(parents=True)
        print("Gazebo only | Ctrl+C to stop |",folder,flush=True)
        trial = Trial()
        result = "INTERRUPTED"
        try:
            result = c.crossing("exp025_"+str(time.time_ns()),robot,
                                lambda:drive(node,rclpy.spin_once,data,start,trial,TwistStamped))
        except Exception as exc:
            result = str(exc)
            raise
        finally:
            report(folder,trial,result.strip())
        if result.strip()!="FINISH":
            raise Abort(result)
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__=="__main__":
    try:
        main()
    except (Abort,ValueError,RuntimeError,KeyboardInterrupt) as exc:
        raise SystemExit(f"Stopped: {exc or 'interrupted'}")
