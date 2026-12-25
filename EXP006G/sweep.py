"""Stationary EXP006G. --sweep moves only d_flank in Gazebo world default."""
import argparse
import csv
from math import cos, sin, radians, isfinite
from pathlib import Path
import re
import subprocess
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"EXP006F"))
from coverage_study import choose
from probe import check_scene, verify_pose, stamp

ANGLES = (30,-30,45,-45,60,-60)
BEAMS = (0,45,-45,30,-30,60,-60)
N = 20


def gz(*args):
    return subprocess.check_output(["gz",*args],text=True,timeout=15,
                                   stderr=subprocess.STDOUT)


def parse_pose(text):
    rows = re.findall(r"(?m)^\s*\[([-+0-9.eE ]+)\]\s*$",text)
    values = tuple(float(x) for row in rows for x in row.split())
    if len(values)!=6 or not all(map(isfinite,values)):
        raise ValueError("Cannot read Gazebo pose: "+text[-400:])
    return values


def pose_of(name):
    return parse_pose(gz("model","-m",name,"--pose"))


def place(xyz):
    x,y,z = xyz
    request = f'name:"d_flank" position:{{x:{x},y:{y},z:{z}}} orientation:{{w:1}}'
    result = gz("service","-s","/world/default/set_pose","--reqtype","gz.msgs.Pose",
                "--reptype","gz.msgs.Boolean","--timeout","5000","--req",request)
    if not re.search(r"data:\s*true",result):
        raise RuntimeError("Gazebo rejected pose: "+result)
    for _ in range(3):
        time.sleep(.5)
        if np.allclose(pose_of("d_flank"),(*xyz,0,0,0),atol=.002,rtol=0):
            return
    raise RuntimeError(f"Could not verify flank at {xyz}")


def target(angle):
    return (1.7*cos(radians(angle)),1.7*sin(radians(angle)),.25)


def sectors(msg):
    # Use actual ROS float32 metadata, including the wrap through zero.
    data = np.asarray(msg.ranges,dtype=float)
    if (len(data)!=360 or not np.isclose(msg.range_max,3.5) or
            not np.isclose(msg.range_min,.12) or
            not np.isclose(msg.angle_increment*359,6.28,atol=.001) or
            not isfinite(msg.angle_min) or
            not np.all(np.isposinf(data) | ((data>=msg.range_min)&(data<=msg.range_max)))):
        raise ValueError("Expected a valid Burger 360-ray scan")
    data = np.minimum(data,3.5)
    degrees = np.degrees(msg.angle_min+msg.angle_increment*np.arange(len(data)))
    def median(angle,width):
        return float(np.median(data[abs((degrees-angle+180)%360-180)<=width]))
    return tuple(median(a,5) for a in BEAMS), {a:median(a,2) for a in ANGLES}


def aligned(checks,angle):
    return (1.25<checks[angle]<1.85 and
            all(v>2.5 for a,v in checks.items() if a!=angle))


def compare(msg,angle):
    values,checks = sectors(msg)
    row = dict(angle_deg=angle,stamp_ns=msg.header.stamp.sec*10**9+msg.header.stamp.nanosec,
               expected="RIGHT" if angle>0 else "LEFT",aligned=int(aligned(checks,angle)))
    row.update({f"range_{a}_m":v for a,v in zip(BEAMS,values)})
    for n in (3,7):
        d = choose(values[:n])
        row.update({f"{k}_{n}":v for k,v in d.items()})
        row[f"away_{n}"] = int(d["turn"]==row["expected"])
        row[f"ties_{n}"] = int(d["tied"])
    return row


def summarize(rows):
    info = dict(angle_deg=rows[0]["angle_deg"],scans=len(rows),
                aligned=sum(r["aligned"] for r in rows))
    for n in (3,7):
        for field in ("away","ties","events","motor_spikes"):
            key = f"{field}_{n}"
            info[key] = sum(r[key] for r in rows)
        turns = [r[f"turn_{n}"] for r in rows]
        info[f"switches_{n}"] = sum(x!=y for x,y in zip(turns,turns[1:]))
    return info


def sweep(original,collect,move=place):
    try:
        for angle in ANGLES:
            print(f"Setting flank to {angle:+} degrees",flush=True)
            move(target(angle))
            collect(angle)
    finally:
        print("Restoring d_flank",original,flush=True)
        move(original)
        print("Original pose verified.",flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sweep",action="store_true",required=True)
    parser.parse_args()
    check_scene(gz("model","--list"),False)
    old = pose_of("d_flank")
    if any(old[3:]) or not np.allclose(pose_of("d_front"),(.8,0,.25,0,0,0),atol=.005):
        raise SystemExit("Expected EXP006D axis-aligned boxes and d_front at (0.8,0,0.25)")
    x,y,_,_,_,yaw = pose_of("burger")
    if max(abs(x),abs(y),abs(yaw))>.05:
        raise SystemExit("Expected Burger facing forward at the origin")
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import LaserScan
    from nav_msgs.msg import Odometry
    rclpy.init()
    node = rclpy.create_node("exp006g_stationary")
    data = {}
    def save(key,msg):
        data[key] = msg,time.monotonic()
    def fresh(seconds):
        deadline = time.monotonic()+seconds
        last = -1
        while time.monotonic()<deadline:
            rclpy.spin_once(node,timeout_sec=.1)
            if "odom" not in data or "scan" not in data:
                continue
            odom,ot = data["odom"]
            msg,st = data["scan"]
            if (stamp(msg)<=last or time.monotonic()-min(st,ot)>1.5 or
                    abs(stamp(msg)-stamp(odom))>.45):
                continue
            verify_pose(odom)
            if node.count_publishers("/cmd_vel"):
                raise RuntimeError("Active velocity publisher")
            last = stamp(msg)
            yield msg
        raise TimeoutError("Timed out waiting for fresh scans and odometry or flank alignment")
    try:
        node.create_subscription(Odometry,"/odom",lambda m:save("odom",m),qos_profile_sensor_data)
        node.create_subscription(LaserScan,"/scan",lambda m:save("scan",m),qos_profile_sensor_data)
        values,_ = sectors(next(fresh(25)))
        choose(values)
        folder = HERE/"results"/str(time.time_ns())
        folder.mkdir(parents=True)
        print("Local results",folder,"| starting pose",old,flush=True)
        with (folder/"scans.csv").open("w",newline="") as log, (folder/"summary.csv").open("w",newline="") as stats:
            def collect(angle):
                data.clear()
                rows = []
                ready = 0
                for msg in fresh(60):
                    if ready<3:
                        _,checks = sectors(msg)
                        ready = ready+1 if aligned(checks,angle) else 0
                        continue
                    row = compare(msg,angle)
                    if not rows:
                        writer = csv.DictWriter(log,fieldnames=list(row))
                        if log.tell()==0:
                            writer.writeheader()
                    writer.writerow(row)
                    log.flush()
                    rows.append(row)
                    if len(rows)==N:
                        break
                info = summarize(rows)
                table = csv.DictWriter(stats,fieldnames=list(info))
                if stats.tell()==0:
                    table.writeheader()
                table.writerow(info)
                stats.flush()
                print(f"{angle:+} deg | away 3: {info['away_3']}/{N}  7: {info['away_7']}/{N}"
                      f" | ties 3: {info['ties_3']}  7: {info['ties_7']} | aligned {info['aligned']}/{N}",flush=True)
                if info["aligned"]!=N:
                    raise RuntimeError("Flank alignment changed during measurement. Inspect scans.csv")
            sweep(old[:3],collect)
        print("Complete:",folder/"summary.csv")
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__=="__main__":
    main()
