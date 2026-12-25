"""EXP-007. Offline adaptive input events with unchanged EXP006H motion limits."""
import csv
from math import cos, sin, radians
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP006H"))
import drive as h

MODES = ("fixed3", "fixed7", "tie", "selective")
SEED = 7007


def ambiguous(values):
    """Predict a tick tie before emitting any input events."""
    front, left, right = values[:3]
    span = 2. if all(x==3.5 or x-.15<=2 for x in (front,left,right)) else h.encoding.FULL
    def tick(x):
        return 190 if x==3.5 else 10+round(179*max(0.,x-.15)/span)
    return tick(left)==tick(right)


def width(mode, phase, msg):
    if mode not in MODES:
        raise ValueError(mode)
    if mode in ("fixed3","fixed7"):
        return int(mode[-1])
    if phase=="ARM":
        values,_ = h.g.sectors(msg)
        return 7 if ambiguous(values) else 3
    # Reuse the full-scan minimum already required by the safety check.
    if mode=="selective" and min(msg.ranges)<=.55:
        return 7
    return 3


def cases():
    rng = np.random.default_rng(SEED)
    for i in range(20):
        for bearing in (30,45,60):
            radius, offset = (1.70,0.) if i==0 else (rng.uniform(1.58,1.86),rng.uniform(-3,3))
            for sign in (1,-1):
                yield dict(pair=i,angle=sign*bearing,radius_m=radius,
                           offset_deg=sign*offset,seed=int(rng.integers(2**31)))


def simulate(case,mode):
    rng = np.random.default_rng(case["seed"])
    trial = h.Trial(case["angle"],3)
    a = radians(case["angle"]+case["offset_deg"])
    r = case["radius_m"]
    trial.boxes = ((.8,0.),(r*cos(a),r*sin(a)))
    x=y=yaw=0.
    rows=[]
    for k in range(127):
        msg = h.b.scan((x,y,yaw),trial.boxes,k,rng.normal(0,.01,360))
        trial.n = width(mode,trial.phase,msg)
        row = trial.step(msg,(x,y,yaw))
        rows.append(row)
        if trial.phase in h.TERMINAL:
            return rows
        x += h.b.DT*row["linear"]*cos(yaw)
        y += h.b.DT*row["linear"]*sin(yaw)
        yaw += h.b.DT*row["angular"]
    raise RuntimeError("Unterminated trial")


def paired(case):
    runs = {mode:simulate(case,mode) for mode in MODES}
    ref = runs["fixed7"]
    def commands(rows):
        return [(r["linear"],r["angular"]) for r in rows]
    for mode,rows in runs.items():
        first,last = rows[0],rows[-1]
        yield dict(**case,mode=mode,initial=first["turn"],initial_events=first["inputs"],
                   result=last["phase"],seconds=last["t_s"],
                   gap_cm=round(100*min(r["gap_proxy_m"] for r in rows),5),
                   narrow=sum(r["inputs"]==3 for r in rows),
                   wide=sum(r["inputs"]==7 for r in rows),
                   inputs=sum(r["inputs"] for r in rows),
                   motor=sum(r["left_spikes"]+r["right_spikes"] for r in rows),
                   matched_commands=commands(rows)==commands(ref))


def summarize(rows):
    for angle in ("all",*h.g.ANGLES):
        subset=[r for r in rows if angle in ("all",r["angle"])]
        reference=sum(r["inputs"] for r in subset if r["mode"]=="fixed7")
        for mode in MODES:
            group=[r for r in subset if r["mode"]==mode]
            def total(key):
                return sum(r[key] for r in group)
            frames=total("narrow")+total("wide")
            yield dict(angle=angle,mode=mode,n=len(group),
                       finished=sum(r["result"]=="FINISH" for r in group),
                       close_stop=sum(r["result"]=="CLOSE_STOP" for r in group),
                       away=sum(r["initial"]==("LEFT" if r["angle"]<0 else "RIGHT") for r in group),
                       matched_commands=total("matched_commands"),
                       mean_min_cm=round(total("gap_cm")/len(group),3),
                       wide_initial=sum(r["initial_events"]==7 for r in group),
                       wide_frames=total("wide"),active_frames=frames,
                       inputs=total("inputs"),events_per_active=round(total("inputs")/frames,4),
                       saved_pct=round(100*(1-total("inputs")/reference),3),motor=total("motor"))


def save(path,rows):
    with path.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__=="__main__":
    out=HERE/"results"
    out.mkdir(exist_ok=True)
    rows=[]
    for i,case in enumerate(cases(),1):
        rows.extend(paired(case))
        if i%12==0:
            print(f"{i}/120 layouts complete",flush=True)
    summary=list(summarize(rows))
    save(out/"trials.csv",rows)
    save(out/"summary.csv",summary)
    for row in summary[:4]:
        print("{mode:10} finish {finished}/{n} | identical commands to fixed7 {matched_commands}/{n} | inputs {inputs} | saved {saved_pct}%".format(**row))
