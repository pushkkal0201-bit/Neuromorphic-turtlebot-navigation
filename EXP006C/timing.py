"""Read-only timing diagnostic for EXP006C. No velocity publisher."""
import csv
import time

def sample(now, odom_wall, scan_wall, skew):
    odom_age, scan_age = now-odom_wall, now-scan_wall
    reasons = []
    if odom_age > 1.5:
        reasons.append("odom_age")
    if scan_age > 1.5:
        reasons.append("scan_age")
    if abs(skew) > .45:
        reasons.append("stamp_skew")
    return dict(odom_age_s=odom_age, scan_age_s=scan_age,
                scan_minus_odom_s=skew, flags="+".join(reasons))


def describe(row):
    return (f"{row['flags'] or 'OK'} | odom age {row['odom_age_s']:.4f}s | "
            f"scan age {row['scan_age_s']:.4f}s | "
            f"scan minus odom {row['scan_minus_odom_s']:+.4f}s")


def monitor(node, spin, path, duration=45, clock=time.monotonic):
    from dodge import stamp
    start = clock()
    latest = node.samples
    maxima = [0.,0.,0.]
    first = None
    count = 0
    writer = None
    with path.open("w",newline="") as out:
        while clock()-start < duration:
            spin(node,timeout_sec=.05)
            now = clock()
            if len(latest)<2:
                continue
            odom,ot = latest["odom"]
            scan,st = latest["scan"]
            row = sample(now,ot,st,stamp(scan)-stamp(odom))
            row.update(elapsed_s=now-start,scan_stamp=stamp(scan),odom_stamp=stamp(odom))
            if writer is None:
                writer = csv.DictWriter(out,fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            count += 1
            maxima = list(map(max,maxima,[row["odom_age_s"],row["scan_age_s"],
                                         abs(row["scan_minus_odom_s"])]))
            if row["flags"] and first is None:
                first = describe(row)
                print("First limit crossing:",first,flush=True)
    if not count:
        raise SystemExit("Missing topics: "+", ".join(sorted({"scan","odom"}-latest.keys())))
    print("Peak observed ages: odom %.4fs, scan %.4fs, absolute skew %.4fs"%tuple(maxima))
    print("Timing limits exceeded" if first else "No limit crossing observed")
    return first


def main():
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import LaserScan
    from dodge import HERE
    rclpy.init()
    node = rclpy.create_node("exp006c_timing")
    try:
        node.samples = {}
        def save(key,msg):
            node.samples[key] = (msg,time.monotonic())
        node.create_subscription(Odometry,"/odom",lambda msg: save("odom",msg),qos_profile_sensor_data)
        node.create_subscription(LaserScan,"/scan",lambda msg: save("scan",msg),qos_profile_sensor_data)
        path = HERE/"results"/f"timing_{time.time_ns()}.csv"
        path.parent.mkdir(exist_ok=True)
        print("Read-only timing check, 45 seconds |",path,flush=True)
        monitor(node,rclpy.spin_once,path)
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
