"""Stationary Gazebo probe. Adds two boxes only with --setup. Never publishes motion."""
import argparse
import math
import subprocess
import time

from benchmark import HERE, Preview, latency, rule, scene, write
from dodge import pose, stamp

NAMES = {"ground_plane", "burger"}


def check_scene(output, setup):
    names = {s.strip()[2:] for s in output.splitlines() if s.strip().startswith("- ")}
    if names != (NAMES if setup else NAMES | {"d_front","d_flank"}):
        raise SystemExit(f"Unexpected scene {names}. Use a fresh empty_world with one Burger for --setup.")


def add_box(name,x,y):
    shape = "<geometry><box><size>0.4 0.4 0.5</size></box></geometry>"
    xml = (f'<sdf version="1.8"><model name="{name}"><static>true</static><link name="body">'
           f'<collision name="collision">{shape}</collision><visual name="visual">{shape}'
           '<material><ambient>0.9 0.22 0.1 1</ambient><diffuse>0.9 0.22 0.1 1</diffuse>'
           '</material></visual></link></model></sdf>')
    subprocess.run(["ros2","run","ros_gz_sim","create","-world","default","-name",name,
                    "-x",str(x),"-y",str(y),"-z","0.25","-string",xml],check=True,timeout=30)


def verify_pose(odom):
    x,y,a = pose(odom)
    twist = odom.twist.twist
    if not (math.hypot(x,y)<.05 and abs(a)<.05 and abs(twist.linear.x)<.01
            and abs(twist.angular.z)<.03):
        raise SystemExit("Start with a stationary, forward-facing Burger at the origin.")


def compare(msg):
    # Independent first-frame choices. No artificial memory across scans.
    r = Preview().accept(msg)
    values = r['left_m'],r['front_m'],r['right_m']
    if not (.54<=values[1]<=.76 and min(values[0],values[2])>1):
        raise ValueError("Outside the armed range")
    return dict(stamp_ns=r['stamp_ns'],left_m=values[0],front_m=values[1],
                right_m=values[2],left_tick=latency(values[0]),right_tick=latency(values[2]),
                raw=rule(values,"raw"),ticks=rule(values,"ticks"),snn=r["action"])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup",choices=["near-left","near-right","far-left","far-right"])
    args=parser.parse_args()
    def models():
        return subprocess.check_output(["gz","model","--list"],text=True,timeout=15)
    check_scene(models(),bool(args.setup))
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import LaserScan
    from nav_msgs.msg import Odometry
    rclpy.init()
    node = rclpy.create_node("exp006d_probe")
    data={}
    def save(key,msg):
        data[key]=(msg,time.monotonic())
    try:
        node.create_subscription(Odometry,"/odom",lambda m: save("odom",m),qos_profile_sensor_data)
        deadline=time.monotonic()+20
        while "odom" not in data and time.monotonic()<deadline:
            rclpy.spin_once(node,timeout_sec=.1)
        if "odom" not in data or node.count_publishers("/cmd_vel"):
            raise SystemExit("Need live odometry and no active command publisher.")
        verify_pose(data["odom"][0])
        if args.setup:
            layout,side=args.setup.split("-")
            boxes=scene(layout,1 if side=="left" else -1,.5,.5)
            for name,(x,y) in zip(("d_front","d_flank"),boxes):
                add_box(name,x-.2,y)
            time.sleep(2)
            check_scene(models(),False)
        node.create_subscription(LaserScan,"/scan",lambda m: save("scan",m),qos_profile_sensor_data)
        deadline=time.monotonic()+45
        last=-1
        rows=[]
        while len(rows)<20 and time.monotonic()<deadline:
            rclpy.spin_once(node,timeout_sec=.1)
            if "scan" not in data:
                continue
            msg,st=data["scan"]
            odom,ot=data["odom"]
            if stamp(msg)<=last or time.monotonic()-min(st,ot)>1.5 or abs(stamp(msg)-stamp(odom))>.45:
                continue
            verify_pose(odom)
            last=stamp(msg)
            try:
                r=compare(msg)
            except ValueError:
                continue
            rows.append(r)
            print(f"{len(rows):02} L/F/R {r['left_m']:.2f} {r['front_m']:.2f} {r['right_m']:.2f}"
                  f" | raw {r['raw']} | ticks {r['ticks']} | SNN {r['snn']}",flush=True)
        if len(rows)<20:
            raise SystemExit(f"Only {len(rows)} usable scans. Check scene and sensor timing.")
        path=HERE/"results"/f"probe_{args.setup or 'existing'}_{time.time_ns()}.csv"
        path.parent.mkdir(exist_ok=True)
        write(path,rows)
        print("Raw vs SNN disagreements:",sum(r["raw"]!=r["snn"] for r in rows),"/ 20")
        print("Ticks vs SNN disagreements:",sum(r["ticks"]!=r["snn"] for r in rows),"/ 20")
        print(path)
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__=="__main__":
    main()
