"""Read-only stationary EXP009 steering preview. No velocity or scene commands."""
import argparse
import csv
from pathlib import Path
import sys
import time
from types import SimpleNamespace as Obj

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"EXP009"))
from navigation import Planner, scores, h, old
from probe import compare, verify_pose
from dodge import stamp, pose

N = 20


def inspect(msg,xyz,side):
    if not np.all(np.isfinite(xyz)) or np.hypot(*xyz[:2])>=.05 or abs(xyz[2])>=.05:
        raise ValueError("Expected stationary Burger at the origin, facing +x")
    values,_ = h.g.sectors(msg)
    ref = compare(msg)
    l,r = ref["left_m"],ref["right_m"]
    hit,clear = (l,r) if side=="left" else (r,l)
    if not (2.3<hit<2.7 and clear>3.35 and min(msg.ranges)>=.20):
        raise ValueError(f"Expected far-{side} scene, got left {l:.2f}, right {r:.2f} m")
    adaptive = h.choose(values)
    a,b = old.margins(msg)
    gate = adaptive["turn"] if abs(a-b)<=.04 else ("LEFT" if a>b else "RIGHT")
    score = scores(msg,xyz)
    sign = 1 if gate=="LEFT" else -1
    planner = Planner("dynamic",sign)
    planner.update(score,0,False)
    row = dict(**ref,adaptive=adaptive["turn"],adaptive_left_tick=adaptive["left_tick"],
               adaptive_right_tick=adaptive["right_tick"],left_margin=a,right_margin=b,
               initial=gate,target_rad=planner.target,expected="RIGHT" if side=="left" else "LEFT")
    return row,planner,score


def analyze(samples,side):
    if len(samples)!=N:
        raise ValueError(f"Need exactly {N} scans")
    rows,pairs=[],[]
    for i,(msg,xyz) in enumerate(samples):
        row,planner,score=inspect(msg,xyz,side)
        if i and not 0<row["stamp_ns"]-rows[-1]["stamp_ns"]<=500_000_000:
            raise ValueError("Duplicate, reversed or discontinuous scan stamps")
        rows.append(row)
        if i%2==0:
            previous=planner
        else:
            previous.update(score,1,False)
            pairs.append(dict(first_ns=rows[-2]["stamp_ns"],second_ns=row["stamp_ns"],
                              initial=rows[-2]["initial"],flipped=previous.flipped,
                              dynamic="LEFT" if previous.sign==1 else "RIGHT",
                              target_rad=previous.target,expected=row["expected"]))
    return rows,pairs


def acquire(node,spin):
    latest={}
    def save(key,msg):
        latest[key]=msg,time.monotonic()
    from rclpy.qos import qos_profile_sensor_data
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import LaserScan
    node.create_subscription(Odometry,"/odom",lambda m:save("odom",m),qos_profile_sensor_data)
    node.create_subscription(LaserScan,"/scan",lambda m:save("scan",m),qos_profile_sensor_data)
    end=time.monotonic()+60
    samples=[]
    while time.monotonic()<end:
        spin(node,timeout_sec=.05)
        if len(latest)<2:
            continue
        msg,st=latest["scan"]
        odom,ot=latest["odom"]
        if samples and stamp(msg)<=stamp(samples[-1][0]):
            continue
        if time.monotonic()-min(st,ot)>1.5 or abs(stamp(msg)-stamp(odom))>.45:
            continue
        if node.count_publishers("/cmd_vel"):
            raise RuntimeError("Stop the active velocity publisher before measuring")
        verify_pose(odom)
        if samples and stamp(msg)-stamp(samples[-1][0])>.500001:
            samples.clear()
        samples.append((msg,pose(odom)))
        if len(samples)==N:
            return samples
    raise RuntimeError(f"Received {len(samples)}/{N} consecutive usable scans. Check /scan and /odom.")


def archive(folder,samples,side):
    folder.mkdir(parents=True)
    messages=[m for m,_ in samples]
    np.savez_compressed(folder/"scans.npz",side=side,
        ranges=np.array([m.ranges for m in messages]),poses=np.array([p for _,p in samples]),
        stamps=np.array([(m.header.stamp.sec,m.header.stamp.nanosec) for m in messages],dtype=np.int64),
        meta=np.array([(m.angle_min,m.angle_increment,m.range_min,m.range_max) for m in messages]))


def load(path):
    with np.load(path,allow_pickle=False) as d:
        side=str(d["side"].item())
        if side not in ("left","right"):
            raise ValueError("Invalid side")
        samples=[]
        for r,p,t,a in zip(d["ranges"],d["poses"],d["stamps"],d["meta"]):
            msg=Obj(ranges=r.tolist(),angle_min=float(a[0]),angle_increment=float(a[1]),
                    range_min=float(a[2]),range_max=float(a[3]),
                    header=Obj(stamp=Obj(sec=int(t[0]),nanosec=int(t[1]))))
            samples.append((msg,tuple(p)))
        return samples,side


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--side",choices=("left","right"),default="left")
    parser.add_argument("--replay",type=Path,help="Recompute from a saved scans.npz without ROS")
    args=parser.parse_args()
    if args.replay:
        samples,side=load(args.replay)
    else:
        import rclpy
        rclpy.init()
        node=rclpy.create_node("exp010b_stationary")
        side=args.side
        print("Listening to /scan and /odom. No motion commands.",flush=True)
        try:
            samples=acquire(node,rclpy.spin_once)
        finally:
            node.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()
    rows,pairs=analyze(samples,side)
    print(f"Far-{side} | expected turn away from flank: {rows[0]['expected']}")
    for label in ("raw","ticks","snn","adaptive","initial"):
        print(f"{label:10} away {sum(r[label]==r['expected'] for r in rows)}/{N}")
    print("Fixed tick ties:",sum(r["left_tick"]==r["right_tick"] for r in rows))
    print("Stationary two-scan preview: away",sum(r["dynamic"]==r["expected"] for r in pairs),
          "/",len(pairs),"| reversals",sum(r["flipped"] for r in pairs))
    if not args.replay:
        folder=HERE/"results"/str(time.time_ns())
        archive(folder,samples,side)
        for name,data in (("decisions",rows),("pairs",pairs)):
            with (folder/(name+".csv")).open("w",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=list(data[0]))
                writer.writeheader()
                writer.writerows(data)
        print("Saved",folder)


if __name__=="__main__":
    try:
        main()
    except (ValueError,RuntimeError,KeyboardInterrupt) as exc:
        sys.exit(f"Stopped: {exc or 'interrupted'}")
