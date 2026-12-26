"""One dynamic far-flank trial in isolated Gazebo. Explicit drive opt-in."""
import argparse
import csv
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"EXP010B"))
import stationary as preview
import navigation as nav
from navigation import h
from dodge import Abort, check_fresh, check_graph, pose, stamp

g = h.g


class Live:
    def __init__(self, side):
        if side not in ("left", "right"):
            raise ValueError("Expected left or right")
        self.side = side
        self.angle = 45 if side == "left" else -45
        self.trial = h.Trial(self.angle, 7)
        self.boxes = ((.8, 0.), (1.86676, 1.86676 if side == "left" else -1.86676))
        self.trial.boxes = self.boxes
        self.k = self.hold = 0
        self.planner = None

    def step(self, msg, xyz):
        trial = self.trial
        if trial.phase in h.TERMINAL:
            raise Abort("Trial already stopped")
        passing = trial.phase in ("SETTLE", "PASS")
        if self.k == 0:
            # Replace the near-flank ARM check with the far-scene preview.
            first, self.planner, _ = preview.inspect(msg, xyz, self.side)
            trial.phase = "TURN"
        elif self.k == 1 or passing:
            g.sectors(msg)  # validate before scoring
            self.planner.update(nav.scores(msg, xyz), self.k, passing)
        if passing:
            self.hold = 3 if nav.width(msg) == 7 else max(0, self.hold-1)
        trial.n = 7 if self.hold else 3
        trial.sign = self.planner.sign
        row = trial.step(msg, xyz)
        if self.k == 0:
            row.update(inputs=7, left_tick=first["adaptive_left_tick"],
                       right_tick=first["adaptive_right_tick"],
                       left_spikes=int(first["adaptive"] == "LEFT"),
                       right_spikes=int(first["adaptive"] == "RIGHT"))
        if trial.phase == "PASS":
            brake = .12*(row["left_spikes"]-row["right_spikes"])
            row["angular"] = max(-.20, min(.20, .9*(self.planner.target-xyz[2])+brake))
        row.update(target_rad=self.planner.target, flipped=self.planner.flipped,
                   changes=self.planner.changes)
        self.k += 1
        return row


def report(folder, trial, rows, result):
    info = dict(side=trial.side, result=result, boxes=trial.boxes,
                initial_turn=rows[0]["turn"] if rows else None, samples=len(rows),
                flipped=rows[-1]["flipped"] if rows else None,
                changes=rows[-1]["changes"] if rows else None,
                min_gap_proxy_m=min((r["gap_proxy_m"] for r in rows), default=None),
                input_events=sum(r["inputs"] for r in rows),
                motor_spikes=sum(r["left_spikes"]+r["right_spikes"] for r in rows))
    (folder/"summary.json").write_text(json.dumps(info, indent=2))
    print(json.dumps(info), flush=True)
    if rows:
        with (folder/"trajectory.csv").open("w", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        template = (h.HERE/"replay.html.in").read_text(encoding="utf-8")
        template = template.replace("006H", "010C").replace("rows[0].inputs+' sectors", "'Dynamic")
        template = template.replace("180*", "160*").replace("-36", "-32").replace("72,72", "64,64").replace(",27,", ",24,")
        (folder/"replay.html").write_text(template.replace("__DATA__", json.dumps([trial.boxes, rows])), encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--gazebo-drive",action="store_true")
    mode.add_argument("--check",action="store_true")
    p.add_argument("--side", choices=("left","right"), required=True)
    args = p.parse_args()
    import rclpy
    from rclpy.signals import SignalHandlerOptions
    from rclpy.qos import qos_profile_sensor_data
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import LaserScan
    from geometry_msgs.msg import TwistStamped
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = rclpy.create_node("exp010c_drive")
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

    def stationary():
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
            preview.inspect(scan, (0.,0.,0.), args.side)
            count += 1
            if count >= 4:
                check_graph(node)
                return pose(odom), scan
        raise Abort("Stationary sensor check timed out")

    try:
        trial = Live(args.side)
        stationary()
        h.validate_scene(node)
        h.origin()
        if not g.np.allclose(g.pose_of("d_flank"), (*trial.boxes[1], .25, 0, 0, 0), atol=.01):
            raise Abort("Wrong far-flank pose")
        start, scan = stationary()
        if args.check:
            first, _, _ = preview.inspect(scan, (0.,0.,0.), args.side)
            print("Stationary scene ready. Preview", first["initial"], "| no motion commands")
            return
        folder = HERE/"results"/str(time.time_ns())
        folder.mkdir(parents=True)
        print("Trial folder",folder,"| Ctrl+C to stop",flush=True)
        rows = []
        result = "INTERRUPTED"
        try:
            pub = node.create_publisher(TwistStamped,"/cmd_vel",1)
            begin = progressed = time.monotonic()
            last = stamp(data["scan"][0])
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
                if rows and now-progressed>1.5:
                    raise Abort("Scan clock stalled")
                if stamp(scan)==last:
                    continue
                if stamp(scan)<last:
                    raise Abort("Scan clock reversed")
                progressed = now
                last = stamp(scan)
                check_graph(node)
                row = trial.step(scan,h.relative(start,pose(odom)))
                row.update(timing)
                send(row["linear"],row["angular"])
                rows.append(row)
                if len(rows)==1 or rows[-2]["phase"]!=row["phase"] or len(rows)%10==0:
                    print("{phase} {turn} x={x:.2f} y={y:.2f} target={target_rad:.2f}".format(**row),flush=True)
                if row["phase"] in h.TERMINAL:
                    result = row["phase"]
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
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__=="__main__":
    try:
        main()
    except (Abort,ValueError,KeyboardInterrupt) as exc:
        sys.exit(f"Stopped: {exc or 'interrupted'}")
