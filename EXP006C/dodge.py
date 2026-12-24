"""Single-box Gazebo experiment. Motion requires --gazebo-drive."""
import argparse
import csv
from math import atan2, inf, isfinite
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP006B"))
from observe import Preview
from timing import sample, describe


class Abort(Exception):
    pass


def stamp(msg):
    t = msg.header.stamp
    return t.sec + t.nanosec * 1e-9


def pose(odom):
    p, q = odom.pose.pose.position, odom.pose.pose.orientation
    return p.x, p.y, atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))


def check_models(output):
    names = {s.strip()[2:] for s in output.splitlines() if s.strip().startswith("- ")}
    if names != {"ground_plane", "burger", "test_obstacle"}:
        raise Abort(f"Expected the single-box Gazebo scene, found {names}")


def check_graph(node):
    endpoints = node.get_subscriptions_info_by_topic("/cmd_vel")
    if (len(endpoints) != 1 or endpoints[0].node_name != "ros_gz_bridge" or
            endpoints[0].topic_type != "geometry_msgs/msg/TwistStamped"):
        raise Abort("Expected one TwistStamped bridge subscriber on /cmd_vel")
    if any(p.node_name != node.get_name()
           for p in node.get_publishers_info_by_topic("/cmd_vel")):
        raise Abort("Another velocity publisher is active")


class Trial:
    def __init__(self):
        self.direction = 0
        self.phase = "ARM"
        self.start = self.last = None
        self.preview = Preview()

    def update(self, scan, xyz):
        x,y,yaw = xyz
        t = stamp(scan)
        if not all(map(isfinite, xyz)) or not -0.1 <= x <= 1.65 or abs(y)>2:
            raise Abort("Outside trial bounds")
        if self.last is not None and not 0 < t-self.last <= .500001:
            raise Abort("Scan clock discontinuity")
        self.last = t
        if self.start is None:
            self.start = t
        if t-self.start > 25:
            raise Abort("Simulation time limit")
        if len(scan.ranges) < 300 or any(v != inf and not scan.range_min <= v <= scan.range_max
                                  for v in scan.ranges):
            raise Abort("Invalid laser return")
        nearest = min(scan.ranges)
        if nearest < .20:
            raise Abort("Close laser return")
        r = self.preview.accept(scan)
        if not r or r["state"] != "drive":
            raise Abort("Invalid preview or close-range override")
        if self.phase == "ARM":
            if not (abs(x-.2)<.06 and abs(y)<.05 and abs(yaw)<.08 and
                    .54 <= r["front_m"] <= .76 and min(r["left_m"],r["right_m"])>1
                    and r["action"] in ("LEFT","RIGHT")):
                raise Abort("Need a stationary forward-facing Burger at x ~0.20 and box ahead")
            self.direction = 1 if r["action"] == "LEFT" else -1
            self.phase = "TURN"
        v = w = 0.
        if self.phase == "TURN":
            if self.direction*yaw < -.10 or t-self.start > 6:
                raise Abort("Turn failed")
            if self.direction*yaw < .77:
                w = .40*self.direction
            else:
                self.phase = "SETTLE"
        elif self.phase in ("SETTLE","PASS"):
            if not .70 <= self.direction*yaw <= 1.08 or r["front_m"] < .8:
                raise Abort("Heading or forward gap failed")
            if x >= 1.45:
                self.phase = "FINISH"
            else:
                self.phase = "PASS"
                v = .10
        return dict(**r, x=x, y=y, yaw=yaw, nearest_m=nearest, phase=self.phase,
                    linear=v, angular=w)


def check_fresh(now, odom_wall, scan_wall, skew):
    row = sample(now, odom_wall, scan_wall, skew)
    if row["flags"]:
        raise Abort("Stale sensor stream | "+describe(row))
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gazebo-drive", action="store_true", required=True)
    parser.parse_args()
    check_models(subprocess.check_output(["gz","model","--list"],text=True,timeout=15))
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from rclpy.signals import SignalHandlerOptions
    from nav_msgs.msg import Odometry
    from geometry_msgs.msg import TwistStamped
    from sensor_msgs.msg import LaserScan

    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = rclpy.create_node("exp006c_dodge")
    data = {}
    def save(key, msg):
        data[key] = (msg, time.monotonic())
    node.create_subscription(Odometry,"/odom",lambda m: save("odom",m),qos_profile_sensor_data)
    node.create_subscription(LaserScan,"/scan",lambda m: save("scan",m),qos_profile_sensor_data)
    pub = None
    def send(v=0.,w=0.):
        msg = TwistStamped()
        msg.header.stamp = node.get_clock().now().to_msg()
        msg.twist.linear.x, msg.twist.angular.z = v,w
        pub.publish(msg)

    trial = Trial()
    folder = HERE/"results"
    folder.mkdir(exist_ok=True)
    path = folder/f"run_{time.time_ns()}.csv"
    print("Gazebo trial | Ctrl+C to stop |",path)
    begin = time.monotonic()
    previous = writer = None
    try:
        with path.open("w",newline="") as out:
            while True:
                rclpy.spin_once(node,timeout_sec=.05)
                now = time.monotonic()
                if now-begin > 150:
                    raise Abort("Wall time limit")
                if pub is None:
                    if now-begin > 20:
                        raise Abort("Waiting for scan or odometry timed out")
                    if len(data)<2 or now-begin < 1:
                        continue
                    check_graph(node)
                    pub = node.create_publisher(TwistStamped,"/cmd_vel",1)
                    continue
                odom,ot = data["odom"]
                scan,st = data["scan"]
                timing = check_fresh(now,ot,st,stamp(scan)-stamp(odom))
                if not pub.get_subscription_count():
                    if previous is not None or now-begin > 20:
                        raise Abort("Bridge disconnected")
                    continue
                if st == previous:
                    continue
                previous = st
                check_graph(node)
                if trial.phase == "ARM" and (abs(odom.twist.twist.linear.x)>.01 or
                                             abs(odom.twist.twist.angular.z)>.03):
                    raise Abort("Robot already moving")
                row = trial.update(scan,pose(odom))
                row.update(timing)
                send(row["linear"],row["angular"])
                if writer is None:
                    writer = csv.DictWriter(out,fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)
                out.flush()
                print(f"{trial.phase:6} x={row['x']:.2f} y={row['y']:.2f} "
                      f"front={row['front_m']:.2f} neural={row['action']}",flush=True)
                if trial.phase == "FINISH":
                    break
    except (Abort, ValueError) as exc:
        if pub is not None:
            send()
        reason = f"{trial.phase} | {exc}"
        path.with_suffix(".stop.txt").write_text(reason + "\n",encoding="utf-8")
        raise
    finally:
        if pub is not None:
            for _ in range(5):
                send()
                time.sleep(.06)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    try:
        main()
    except (Abort, ValueError, KeyboardInterrupt) as exc:
        sys.exit(f"Trial stopped: {exc or 'interrupted'}")
