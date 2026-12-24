"""Passive Gazebo /scan to EXP004B steering preview. No velocity publisher."""
import csv
import math
from pathlib import Path
from statistics import median
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP004"))
from recovery import Controller, Recovery, DT, ANGLES

FRAME_NS = round(DT * 1e9)


def sectors(scan):
    """Median over +/- 5 degrees around each EXP002 ray, including wraparound."""
    if not (0 < scan.range_min < scan.range_max < math.inf and
            math.isfinite(scan.angle_min) and 0 < scan.angle_increment <= math.pi):
        raise ValueError("invalid scan metadata")
    bins = [[] for _ in ANGLES]
    for i, value in enumerate(scan.ranges):
        if value == math.inf:
            value = scan.range_max
        if not scan.range_min <= value <= scan.range_max:
            continue
        angle = math.degrees(scan.angle_min + i * scan.angle_increment)
        for group, center in zip(bins, ANGLES):
            if abs((angle - center + 180) % 360 - 180) <= 5:
                group.append(value)
    if not all(bins):
        raise ValueError("missing sector")
    return tuple(map(median, bins))


class Preview:
    def __init__(self):
        self.net = Controller()
        self.guard = Recovery()
        self.last = None
        self.previous = None
        self.remainder = 0

    def step(self, ranges):
        nominal, ticks, spikes = self.net.step(ranges)
        (left, right), state = self.guard.step(ranges, nominal)
        action = ("STOP" if left == right == 0 else "LEFT" if left < right
                  else "RIGHT" if left > right else "STRAIGHT")
        return dict(action=action, state=state, front_tick=ticks[1],
                    left_spikes=len(spikes[0]), right_spikes=len(spikes[1]))

    def accept(self, scan):
        stamp = scan.header.stamp
        now = stamp.sec * 10**9 + stamp.nanosec
        try:
            ranges = sectors(scan)
        except ValueError:
            self.__init__()
            raise
        if self.last is None or now < self.last or now-self.last > 500_000_000:
            self.__init__()
            frames = 1
            reset = True
        else:
            frames, rem = divmod(now-self.last+self.remainder, FRAME_NS)
            if frames == 0:
                return None
            self.remainder = rem
            reset = False
            for _ in range(frames-1):
                self.step(self.previous)
        self.last, self.previous = now, ranges
        return dict(stamp_ns=now, reset=reset, frames=frames,
                    left_m=ranges[0], front_m=ranges[1], right_m=ranges[2],
                    **self.step(ranges))


def collect(node, spin, msg_type, qos, stream, count=20):
    preview = Preview()
    writer = None
    received = 0

    def callback(scan):
        nonlocal received, writer
        try:
            row = preview.accept(scan)
        except ValueError as exc:
            print("Skipped:", exc)
            return
        if row is None:
            return
        if writer is None:
            writer = csv.DictWriter(stream, fieldnames=list(row))
            writer.writeheader()
        writer.writerow(row)
        stream.flush()
        received += 1
        print(f"{received:02}  L/F/R (m) {row['left_m']:.2f} / {row['front_m']:.2f} / "
              f"{row['right_m']:.2f}  spikes {row['left_spikes']},{row['right_spikes']}  "
              f"{row['state']} {row['action']}", flush=True)

    node.create_subscription(msg_type, "/scan", callback, qos)
    deadline = time.monotonic() + 45
    while received < count and time.monotonic() < deadline:
        spin(node, timeout_sec=.5)
    if received < count:
        raise SystemExit(f"Only {received}/{count} scans. Check Gazebo play and /scan.")


def main():
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import LaserScan

    out = HERE / "results"
    out.mkdir(exist_ok=True)
    path = out / f"preview_{time.time_ns()}.csv"
    rclpy.init()
    node = rclpy.create_node("exp006b_preview")
    print("READ ONLY | waiting for /scan | log", path)
    try:
        with path.open("w", newline="") as stream:
            collect(node, rclpy.spin_once, LaserScan, qos_profile_sensor_data, stream)
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
