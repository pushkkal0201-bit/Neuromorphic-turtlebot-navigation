"""Stationary Gazebo Burger, one temporary moving visual target. No robot publisher."""
from pathlib import Path
import argparse
import xml.etree.ElementTree as ET
import re
import subprocess
import sys
import time
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"EXP024"))
import probe024 as p

s, r = p.station, p.r
SCENE = {"ground_plane","burger","d_front","d_flank"}
SIDE = (s.ANGLES > .23) & (s.ANGLES < 2.91)
N = 80


def guard(name):
    if not re.fullmatch(r"exp025_[0-9]+",name):
        raise ValueError("Expected unique EXP025 target name")


def model(name, robot):
    guard(name)
    x,y,z,roll,pitch,yaw = robot
    dx = -.032*np.cos(pitch) + .171*np.cos(roll)*np.sin(pitch)
    dy = -.171*np.sin(roll)
    px = x+(dx-.60)*np.cos(yaw)-(dy+.19)*np.sin(yaw)
    py = y+(dx-.60)*np.sin(yaw)+(dy+.19)*np.cos(yaw)
    return f"""<sdf version="1.8"><model name="{name}">
    <pose>{px} {py} 0.2 0 0 {yaw}</pose>
    <link name="panel"><gravity>false</gravity>
    <visual name="red"><geometry><box><size>0.04 0.02 0.36</size></box></geometry>
    <material><ambient>1 0.05 0 1</ambient><diffuse>1 0.05 0 1</diffuse></material>
    </visual></link>
    <plugin filename="gz-sim-velocity-control-system" name="gz::sim::systems::VelocityControl">
    <topic>/model/{name}/target_velocity</topic><initial_linear>0.08 0 0</initial_linear>
    </plugin></model></sdf>"""


def cleanup(name):
    guard(name)
    for _ in range(3):
        try:
            if name not in s.names():
                return
            s.g.gz("service","-s","/world/default/remove","--reqtype","gz.msgs.Entity",
                   "--reptype","gz.msgs.Boolean","--timeout","9000","--req",
                   f'name:"{name}" type:MODEL')
            time.sleep(.6)
            if name not in s.names():
                return
        except (ValueError, subprocess.SubprocessError):
            time.sleep(1)
    raise RuntimeError(f"Check Gazebo. Could not confirm removal of {name}")


def crossing(name, robot, collect):
    xml = model(name, robot)
    x,y,z,_,_,yaw = ET.fromstring(xml).findtext("model/pose").split()
    if s.names() != SCENE:
        raise ValueError("Scene changed before spawn")
    print("Temporary target",name,flush=True)
    try:
        subprocess.run(["ros2","run","ros_gz_sim","create","-world","default","-name",name,
                        "-x",x,"-y",y,"-z",z,"-Y",yaw,"-string",xml], check=True,timeout=35)
        return collect()
    finally:
        cleanup(name)


def analyze(frames):
    t = np.array([stamp for stamp,_ in frames])
    x = np.stack([scan for _,scan in frames])
    grid = np.arange(N)*.2
    if x.shape != (N,360) or not np.allclose(t-t[0],grid,atol=1e-6,rtol=0):
        raise ValueError("Need 80 uninterrupted 5 Hz scans")
    masks = r.detect(x,grid)
    masks["motion_pair"] = r.a.detect(x,grid,"motion_pair")
    masks["raw"] = x < r.io.LIMIT
    near = (x < .43) & SIDE
    bearing = np.array([np.median(np.degrees(s.ANGLES[row])) if row.any() else np.nan
                        for row in near])
    # Require observed rear-left to front-left travel across the side window.
    back = np.flatnonzero(bearing > 120)
    middle = np.flatnonzero(np.abs(bearing-90) < 12)
    front = np.flatnonzero(bearing < 60)
    if not (back.size and front.size and np.count_nonzero(
            (middle > back[0]) & (middle < front[-1])) >= 2):
        raise ValueError("Crossing unconfirmed. Check target motion and Gazebo rendering.")
    raw = np.flatnonzero(masks["raw"][:,SIDE].any(axis=1))
    if not raw.size:
        raise ValueError("No side return below 20 cm. Timing unavailable.")
    rows = []
    for method in ("raw","fixed","adaptive","approach","motion_pair"):
        mask = masks[method][:,SIDE]
        active = np.flatnonzero(mask.any(axis=1))
        unsupported = int((mask & ~masks["raw"][:,SIDE]).sum())
        if method == "approach" and unsupported:
            raise ValueError("Corrected detector emitted unsupported spike")
        rows.append(dict(method=method, alarm_frames=len(active), events=int(mask.sum()),
                         unsupported=unsupported, first_ms=int(200*(active[0]-raw[0]))
                         if active.size else "miss"))
    trace = [dict(stamp_s=stamp, bearing_deg=bearing[i], nearest_m=float(x[i,SIDE].min()),
                  **{row["method"]:int(masks[row["method"]][i,SIDE].sum()) for row in rows})
             for i,stamp in enumerate(t)]
    return rows,trace


def run(node, spin, data, move):
    if s.names() != SCENE:
        raise ValueError("Expected ground_plane, burger, d_front and d_flank")
    robot = s.retry_read(s.g.pose_of,"burger")
    if not np.allclose(robot,(0,0,.01,0,0,0),atol=.025,rtol=0):
        raise ValueError("Burger away from the EXP014 start")
    def collect(count):
        until = time.monotonic()+.6
        while time.monotonic()<until:
            spin(node,timeout_sec=.02)
        return s.capture(node,spin,data,count)
    initial = collect(8)
    s.ready(initial)
    if any((scan[SIDE] < .43).any() for _,scan in initial):
        raise ValueError("Left sweep area already occupied")
    print("Ready. Stationary Burger and clear side window.",flush=True)
    if not move:
        return
    folder = HERE/"results"/str(time.time_ns())
    folder.mkdir(parents=True)
    print("Saving locally",folder,flush=True)
    frames = crossing("exp025_"+str(time.time_ns()),robot,lambda:collect(N))
    np.savez_compressed(folder/"scans.npz",stamp_s=[t for t,_ in frames],
                        ranges=np.stack([x for _,x in frames]))
    if not np.allclose(robot,s.retry_read(s.g.pose_of,"burger"),atol=.003,rtol=0):
        raise ValueError("Burger pose changed")
    rows,trace = analyze(frames)
    r.io.save(folder/"summary.csv",rows)
    r.io.save(folder/"trace.csv",trace)
    print("Crossing confirmed. Temporary target removed.")
    for row in rows:
        print("{method:12} alarm frames {alarm_frames}/80 | first relative to raw (ms) "
              "{first_ms} | unsupported {unsupported}".format(**row))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check",action="store_true")
    group.add_argument("--crossing",action="store_true")
    args = parser.parse_args()
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import LaserScan
    from nav_msgs.msg import Odometry
    rclpy.init()
    node = rclpy.create_node("exp025_observer")
    data = {}
    def save(key,msg):
        data[key] = msg,time.monotonic()
    try:
        node.create_subscription(Odometry,"/odom",lambda msg:save("odom",msg),qos_profile_sensor_data)
        node.create_subscription(LaserScan,"/scan",lambda msg:save("scan",msg),qos_profile_sensor_data)
        run(node,rclpy.spin_once,data,args.crossing)
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    try:
        main()
    except (ValueError,RuntimeError,subprocess.SubprocessError) as exc:
        raise SystemExit(f"Stopped: {exc}")
