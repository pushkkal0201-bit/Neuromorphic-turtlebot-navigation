"""EXP014. Stationary Gazebo side-target measurements. No velocity publisher."""
import argparse
import csv
from math import cos, sin, hypot, isfinite
from pathlib import Path
import re
import subprocess
import sys
import time
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"EXP006G"))
import sweep as g
from dodge import stamp, pose

DISTANCES = (.27, .23, .18)
N = 40
ANGLES = np.linspace(0, 6.28, 360)
SIDES = (("broad",90,.16), ("narrow",269,.004))


def targets(robot, distance):
    """Centre each face on a sampled ray, accounting for the LiDAR mount."""
    x,y,z,roll,pitch,yaw = robot
    dx = -.032*cos(pitch) + .171*cos(roll)*sin(pitch)
    dy = -.171*sin(roll)
    sx = x + dx*cos(yaw) - dy*sin(yaw)
    sy = y + dx*sin(yaw) + dy*cos(yaw)
    for label,ray,width in SIDES:
        angle = yaw + ANGLES[ray]
        yield label, sx+distance*cos(angle), sy+distance*sin(angle)+(.01 if ray==90 else -.01), width


def model(name, robot, distance):
    links = []
    for label,x,y,width in targets(robot,distance):
        links.append(f'<link name="{label}"><pose>{x} {y} 0.2 0 0 0</pose>'
                     f'<visual name="panel"><geometry><box><size>{width} 0.02 0.4</size>'
                     '</box></geometry><material><diffuse>0.1 0.7 0.8 1</diffuse>'
                     '</material></visual></link>')
    return f'<sdf version="1.8"><model name="{name}"><static>true</static>'+''.join(links)+'</model></sdf>'


def retry_read(fn, *args):
    for attempt in range(3):
        try:
            return fn(*args)
        except (ValueError, subprocess.SubprocessError):
            if attempt == 2:
                raise
            time.sleep(2)


def names():
    return retry_read(read_models)


def read_models():
    models = set(re.findall(r"(?m)^\s*- (\S+)\s*$",g.gz("model","--list")))
    if not {"ground_plane","burger"}.issubset(models):
        raise ValueError("Cannot verify Gazebo scene")
    return models


def cleanup(name):
    # Only the unique model for this run is eligible for removal.
    if not re.fullmatch(r"exp014_[0-9]+",name):
        raise ValueError("Unexpected target name")
    for _ in range(3):
        try:
            if name not in names():
                return
            g.gz("service","-s","/world/default/remove","--reqtype","gz.msgs.Entity",
                 "--reptype","gz.msgs.Boolean","--timeout","9000","--req",
                 f'name:"{name}" type:MODEL')
            time.sleep(1)
            if name not in names():
                return
        except (ValueError,subprocess.SubprocessError):
            time.sleep(1)
    raise RuntimeError(f"Cannot verify removal of {name}. Inspect Gazebo before continuing.")


def still(odom, start):
    xyz = pose(odom)
    t = odom.twist.twist
    if not (all(map(isfinite, xyz)) and hypot(t.linear.x,t.linear.y)<.005
            and abs(t.angular.z)<.01 and hypot(xyz[0]-start[0],xyz[1]-start[1])<.003
            and abs(xyz[2]-start[2])<.005):
        raise ValueError("Robot motion detected")


def capture(node, spin, data, count, floor=-1):
    data.clear()
    deadline = time.monotonic()+30+2*count
    frames = []
    start = None
    while time.monotonic()<deadline:
        spin(node,timeout_sec=.05)
        if len(data)<2:
            continue
        scan,st = data["scan"]
        odom,ot = data["odom"]
        t = stamp(scan)
        if t<=floor or abs(t-stamp(odom))>.45 or time.monotonic()-min(st,ot)>1.5:
            continue
        if frames and t-floor>.31:
            raise ValueError("Scan gap. Repeat with Gazebo unpaused.")
        if node.count_publishers("/cmd_vel"):
            raise ValueError("Stop all velocity publishers first")
        g.sectors(scan)
        if abs(scan.angle_min)>1e-5:
            raise ValueError("Unexpected scan orientation")
        start = start or pose(odom)
        still(odom,start)
        frames.append((t,np.array(scan.ranges,dtype=float)))
        floor = t
        if len(frames)==count:
            return frames
    raise RuntimeError("Timed out waiting for fresh scan and odometry")


def analyze(frames, label, ray, distance):
    if not frames:
        raise ValueError("Empty sample")
    # Same 41 rays per side, indexed by angle. Exclude returns beyond 35 cm.
    r = np.stack([v[ray-20:ray+21] for _,v in frames])
    hit = r < .35
    low = r < .20
    streak = np.zeros(41,dtype=int)
    peak = 0
    for mask in low:
        streak = (streak+1)*mask
        peak = max(peak,int(streak.max()))
    center = r[:,20][hit[:,20]]
    return dict(target=label,nominal_m=distance,scans=len(r),
                detected=int(hit.any(axis=1).sum()),center_hits=len(center),
                median_rays=float(np.median(hit.sum(axis=1))),
                center_mean_m=round(float(center.mean()),5) if len(center) else "",
                center_sd_m=round(float(center.std(ddof=1)),5) if len(center)>1 else "",
                below_20cm=int(low.any(axis=1).sum()),
                isolated=int((low.sum(axis=1)==1).sum()),peak_same_ray=peak)


def ready(frames):
    for _,r in frames:
        if not .54 < np.median(r[[358,359,0,1,2]]) < .76:
            raise ValueError("Expected d_front near 0.64 m")
        if any(min(r[i-20:i+21])<.35 for _,i,_ in SIDES):
            raise ValueError("Side window obstructed")


def measure(robot, distance, acquire, folder, summary):
    name = "exp014_"+str(time.time_ns())
    if name in names():
        raise RuntimeError("Name collision")
    print("Temporary target",name,"at",distance,"m",flush=True)
    try:
        subprocess.run(["ros2","run","ros_gz_sim","create","-world","default","-name",name,
                        "-string",model(name,robot,distance)],check=True,timeout=35)
        time.sleep(2)
        if name not in names():
            raise RuntimeError("Target creation could not be verified")
        warm = acquire(5)
        frames = acquire(N,warm[-1][0])
        with (folder/f"scan_{round(distance*100)}cm.csv").open("w",newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["stamp_s"]+[f"ray_{i}" for i in range(360)])
            writer.writerows([t,*r] for t,r in frames)
        rows = [analyze(frames,label,ray,distance) for label,ray,_ in SIDES]
        broad = rows[0]
        if (broad["center_hits"]<.9*N or abs(broad["center_mean_m"]-distance)>.03
                or broad["median_rays"]<10):
            raise ValueError("Broad control failed. Inspect scene and rendering.")
        for row in rows:
            print("{target} {nominal_m} m | detected {detected}/{scans} | below 20 cm {below_20cm} | isolated {isolated} | streak {peak_same_ray}".format(**row),flush=True)
            summary.append(row)
    finally:
        cleanup(name)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--check",action="store_true")
    group.add_argument("--measure",action="store_true")
    args = p.parse_args()
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import LaserScan
    from nav_msgs.msg import Odometry
    rclpy.init()
    node = rclpy.create_node("exp014_stationary")
    data = {}
    def save(key,msg):
        data[key] = msg,time.monotonic()
    def acquire(count,floor=-1):
        return capture(node,rclpy.spin_once,data,count,floor)
    try:
        node.create_subscription(Odometry,"/odom",lambda m:save("odom",m),qos_profile_sensor_data)
        node.create_subscription(LaserScan,"/scan",lambda m:save("scan",m),qos_profile_sensor_data)
        expected = {"burger","ground_plane","d_front","d_flank"}
        if names()!=expected:
            raise ValueError("Expected the four EXP010C models")
        robot = retry_read(g.pose_of,"burger")
        if not np.allclose(robot,(0,0,.01,0,0,0),atol=.025):
            raise ValueError("Expected stationary Burger at origin")
        ready(acquire(6))
        print("Stationary check passed. Side windows clear.",flush=True)
        if args.check:
            return
        folder = HERE/"results"/str(time.time_ns())
        folder.mkdir(parents=True)
        print("Saving",folder,flush=True)
        summary = []
        for distance in DISTANCES:
            if not np.allclose(robot,retry_read(g.pose_of,"burger"),atol=.002,rtol=0):
                raise ValueError("Burger pose changed")
            measure(robot,distance,acquire,folder,summary)
            time.sleep(2)
            ready(acquire(6)[-3:])
            with (folder/"summary.csv").open("w",newline="") as f:
                w = csv.DictWriter(f,fieldnames=list(summary[0]))
                w.writeheader()
                w.writerows(summary)
        print("Complete. Temporary targets removed.",folder/"summary.csv")
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__=="__main__":
    main()
