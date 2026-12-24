"""Matched randomized 2D avoidance trials. Run with python run.py."""
import csv
import json
import math
import random
import sys
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP004"))
from recovery import Recovery, Controller, CRUISE, STEPS
from EXP002.robot import W, H, DT, ANGLES, RADIUS, move, ray

MODES = ("rule", "snn", "guarded")
SPEEDS = (.20, .30, .40)
NOISE = (0, 2, 5, 10)
SEED = 241226


def gap(pose, circles):
    x, y, _ = pose
    return min(x, W-x, y, H-y,
               *(math.hypot(x-a, y-b)-r for a,b,r in circles)) - RADIUS


def cases(seed=SEED):
    rng = random.Random(seed)
    for speed in SPEEDS:
        for noise in NOISE:
            for rep in range(10):
                circles = []
                for _ in range(1000):
                    r = rng.uniform(.15, .35)
                    x, y = rng.uniform(r, W-r), rng.uniform(r, H-r)
                    if all(math.hypot(x-a, y-b) > r+s for a,b,s in circles):
                        circles.append((x,y,r))
                    if len(circles) == 4:
                        break
                else:
                    raise RuntimeError("No valid layout")
                for _ in range(1000):
                    start = (rng.uniform(0,W), rng.uniform(0,H), rng.uniform(-math.pi,math.pi))
                    if gap(start, circles) >= .03:
                        break
                else:
                    raise RuntimeError("No valid pose")
                yield dict(case=f"{round(speed*100)}-{noise}-{rep}", speed=speed,
                           noise_cm=noise, start=start, circles=circles,
                           noise_seed=rng.getrandbits(32))


def rule(ranges):
    left, front, right = ranges
    if front <= .80:
        return (-.13, CRUISE) if left >= right else (CRUISE, -.13)
    if min(left,right) <= .68:
        return (CRUISE,-.13) if left < right else (-.13,CRUISE)
    return (CRUISE, CRUISE)


def simulate(case, mode, trace=None):
    if mode not in MODES:
        raise ValueError(mode)
    rng = random.Random(case["noise_seed"])
    pose, circles = case["start"], case["circles"]
    net, guard = Controller(), Recovery()
    wheels = (case["speed"],)*2
    path, minimum = 0., math.inf
    spikes = stops = 0
    for k in range(STEPS+1):
        if trace is not None:
            trace.append(pose)
        clearance = gap(pose, circles)
        minimum = min(minimum, clearance)
        hit = clearance <= 1e-10
        if hit or k == STEPS:
            break
        # Same Gaussian draws by frame and sensor across all three policies.
        ranges = tuple(max(0., ray(pose,a,circles) + rng.gauss(0,case["noise_cm"]/100))
                       for a in ANGLES)
        if mode == "rule":
            pending = rule(ranges)
        else:
            pending, _, events = net.step(ranges)
            spikes += sum(map(len, events))
            if mode == "guarded":
                pending, state = guard.step(ranges, pending)
                stops += state == "stop"
        new = move(pose, *wheels, DT)
        path += math.dist(pose[:2],new[:2])
        pose = new
        wheels = tuple(v*case["speed"]/CRUISE for v in pending)
    return dict(case=case["case"], speed=case["speed"], noise_cm=case["noise_cm"],
                mode=mode, contact=int(hit), moving_clear=int(not hit and path >= .5),
                seconds=k*DT, min_gap_m=round(minimum,6), path_m=round(path,6),
                motor_spikes=spikes if mode != "rule" else "", stops=stops)


def paired(rows, base):
    by_mode = {m:{r["case"]:r["contact"] for r in rows if r["mode"]==m}
               for m in (base,"guarded")}
    a,b = by_mode.values()
    if not a or a.keys() != b.keys():
        raise ValueError("Incomplete pairs")
    wins = sum(a[i] > b[i] for i in a)
    losses = sum(a[i] < b[i] for i in a)
    n = wins + losses
    p = min(1., 2*sum(math.comb(n,i) for i in range(min(wins,losses)+1))/2**n)
    return dict(baseline=base, avoided=wins, added=losses,
                net_reduction_pp=round(100*(wins-losses)/len(a),3), exact_p=round(p,10))


def summarize(rows):
    for key, values in [("all",[None]),("speed",SPEEDS),("noise_cm",NOISE)]:
        for value in values:
            for mode in MODES:
                group = [r for r in rows if r["mode"] == mode and r.get(key)==value]
                yield dict(group=key,value=value,mode=mode,n=len(group),
                           contacts=sum(r["contact"] for r in group),
                           moving_clear=sum(r["moving_clear"] for r in group),
                           median_gap_m=median(r["min_gap_m"] for r in group),
                           median_path_m=median(r["path_m"] for r in group),
                           median_spikes=median(r["motor_spikes"] for r in group)
                           if mode != "rule" else "")


def save(path, rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    out = HERE/"results"
    out.mkdir(exist_ok=True)
    layouts = list(cases())
    (out/"cases.json").write_text(json.dumps(layouts,indent=2),encoding="utf-8")
    rows = [simulate(c,m) for c in layouts for m in MODES]
    summary = list(summarize(rows))
    comparisons = [paired(rows,m) for m in MODES[:2]]
    for name,data in [("trials",rows),("summary",summary),("paired",comparisons)]:
        save(out/(name+".csv"),data)
    for r in summary[:3]:
        print(r["mode"],r["contacts"],"contacts,",r["moving_clear"],"moving clear of",r["n"])
    for item in comparisons:
        print(item)
    from chart import plot
    plot(simulate, summary, rows, layouts, out/"overview.png")
    print(out/"overview.png")


if __name__ == "__main__":
    main()
