"""Read-only stationary LiDAR capture, recorded controls and synthetic validation."""
import argparse
from itertools import product
from pathlib import Path
import sys
import time
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / p) for p in ("EXP023","EXP014")]
import repair023 as r
import stationary014 as station

METHODS = ("fixed", "adaptive", "approach")


def analyze(label, x, t, windows):
    x, t = np.asarray(x,float), np.asarray(t,float)
    if x.shape != (40,360) or t.shape != (40,):
        raise ValueError("Need 40 full scans")
    # Gazebo timestamps can have roundoff after conversion to seconds.
    elapsed = t-t[0]
    grid = np.arange(40)*.2
    if not np.allclose(elapsed, grid, rtol=0, atol=1e-6):
        raise ValueError("Need uninterrupted 5 Hz simulation timestamps. Repeat capture.")
    masks = r.detect(x, grid)
    if np.any(masks["approach"] & ~(x < r.io.LIMIT)):
        raise RuntimeError("Unsupported corrected spike")
    rows = []
    for name, window in windows:
        raw = x[:,window] < r.io.LIMIT
        for method in METHODS:
            mask = masks[method][:,window]
            alarms = np.flatnonzero(mask.any(axis=1))
            rows.append(dict(source=label, window=name, method=method, scans=len(x),
                             raw_frames=int(raw.any(axis=1).sum()), alarm_frames=len(alarms),
                             first_ms=int(200*alarms[0]) if len(alarms) else "",
                             events=int(mask.sum()), unsupported=int((mask & ~raw).sum())))
    return rows


def replay(folder):
    # Validate all six window summaries against the original recordings.
    list(r.io.recordings(folder))
    rows = []
    for cm in (18,23,27):
        data = np.loadtxt(folder/f"scan_{cm}cm.csv", delimiter=",", skiprows=1)
        windows = [(name,slice(i-20,i+21)) for name,i in r.io.SIDES]
        rows.extend(analyze(f"{cm}cm",data[:,1:],data[:,0],windows))
    return rows


def listen(node, spin, odom, scan, qos):
    data = {}
    def save(key, msg):
        data[key] = msg, time.monotonic()
    node.create_subscription(odom,"/odom",lambda msg:save("odom",msg),qos)
    node.create_subscription(scan,"/scan",lambda msg:save("scan",msg),qos)
    frames = station.capture(node,spin,data,40)
    station.ready(frames)
    return np.stack([x for _,x in frames]), np.array([t for t,_ in frames])


def live():
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import LaserScan
    from nav_msgs.msg import Odometry
    if station.names() != {"ground_plane","burger","d_front","d_flank"}:
        raise ValueError("Expected the four-model EXP-014 scene")
    rclpy.init()
    node = rclpy.create_node("exp024_observer")
    try:
        print("Read only | waiting for 40 stationary scans",flush=True)
        return listen(node,rclpy.spin_once,Odometry,LaserScan,qos_profile_sensor_data)
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


def validate():
    rows = []
    for path,hz,condition,seed in product(r.a.s.PATHS,(5,10,20),("noise","both"),range(48,60)):
        x,t,truth,owner = r.a.s.scene(path,1,hz,condition,seed)
        masks = r.detect(x,t)
        if np.any(masks["approach"] & ~(x < r.io.LIMIT)):
            raise ValueError("Unsupported approach spike")
        for method in METHODS:
            rows.append(dict(path=path, clutter=1, hz=hz, condition=condition, seed=seed, method=method,
                             **r.a.s.score(masks[method],t,truth,owner)))
    return rows, list(r.a.s.summarize(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--live",action="store_true")
    group.add_argument("--recording",type=Path)
    group.add_argument("--validate",action="store_true")
    args = parser.parse_args()
    folder = HERE/"results"/str(time.time_ns())
    if args.validate:
        trials, rows = validate()
        r.io.save(folder/"trials.csv",trials)
        r.io.save(folder/"summary.csv",rows)
        if r.io.read(folder/"summary.csv") != r.io.read(HERE/"reference/summary.csv"):
            raise ValueError("Synthetic summary mismatch")
        for row in rows:
            if row["axis"] == "all":
                print("{method:10} hits {hits}/{sampled} | false {false}/{clear}".format(**row))
        print("Verified 216 synthetic episodes",folder)
        return
    if args.live:
        x,t = live()
        rows = analyze("live",x,t,[("full",slice(None))])
        print(f"Median front {np.median(x[:,[358,359,0,1,2]]):.3f} m")
        folder.mkdir(parents=True)
        np.savez_compressed(folder/"live.npz", stamp_s=t, ranges=x)
    else:
        rows = replay(args.recording)
    r.io.save(folder/"summary.csv",rows)
    for row in rows:
        print("{source} {window:6} {method:9} raw {raw_frames}/40 | alarm {alarm_frames}/40 "
              "| unsupported {unsupported}".format(**row))
    print("Saved locally",folder)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError) as exc:
        raise SystemExit(f"Stopped: {exc}")
