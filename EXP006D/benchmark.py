"""EXP-006D. Matched single-turn trials with two boxes. SI units."""
import csv
import math
from pathlib import Path
import sys
from types import SimpleNamespace as Obj

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP006C"))
from dodge import Abort, Trial
from observe import Preview, sectors
from controller import latency

SEED = 625
MODES = ("raw", "ticks", "snn")
TYPES = ("near", "far", "offset")
DT = .2
HALF = .20
RADIUS = .15
OFFSET = .032
ANGLES = np.linspace(0, 6.28, 360)
START = (.20, 0., 0.)


def scene(kind, sign, u, v):
    # sign +1 places the second box on the left. Mirror with -1.
    distance, degrees = {
        "near": (1.48+.35*u, 42+6*v),
        "far": (2.57+.14*u, 44+2*v),
        "offset": (1.45+.25*u, 28+6*v),
    }[kind]
    a = math.radians(degrees)
    return ((1., 0.), (.2+distance*math.cos(a), sign*distance*math.sin(a)))


def scan(pose, boxes, k, noise):
    """Intersect each ray with both axis-aligned squares using slab intervals."""
    x,y,yaw = pose
    origin = (x-OFFSET*math.cos(yaw),y-OFFSET*math.sin(yaw))
    dirs = np.cos(ANGLES+yaw),np.sin(ANGLES+yaw)
    ranges = np.full(360,np.inf)
    for box in boxes:
        low, high = 0.,3.5
        for c,p,d in zip(box,origin,dirs):
            parallel = np.abs(d)<1e-12
            safe = np.where(parallel,1.,d)
            a,b = (c-p-HALF)/safe,(c-p+HALF)/safe
            low = np.maximum(low,np.where(parallel,0.,np.minimum(a,b)))
            high = np.minimum(high,np.where(parallel,
                np.inf if abs(c-p)<=HALF else -np.inf,np.maximum(a,b)))
        ranges = np.minimum(ranges,np.where(low<=high,low,np.inf))
    ranges = np.clip(ranges+noise,.12,np.inf)
    ranges[ranges>3.5] = np.inf
    stamp = Obj(sec=k//5,nanosec=(k%5)*200000000)
    return Obj(header=Obj(stamp=stamp),ranges=ranges.tolist(),range_min=.12,
               range_max=3.5,angle_min=0.,angle_increment=6.28/359)


def rule(values, mode):
    left,front,right = values
    if mode == "ticks":
        left,front,right = map(latency,values)
        active = front <= 69
    elif mode == "raw":
        active = front <= .80
    else:
        raise ValueError(mode)
    return ("LEFT" if left>=right else "RIGHT") if active else "STRAIGHT"


class Baseline:
    """Same front recovery veto as EXP004B. Only the initial choice is used."""
    def __init__(self,mode):
        self.mode = mode

    def accept(self,msg):
        values = sectors(msg)
        return dict(left_m=values[0],front_m=values[1],right_m=values[2],
                    action=rule(values,self.mode),
                    state="stop" if values[1]-.15<=.10 else "drive")


def clearance(pose,boxes):
    return min(math.hypot(max(0,abs(pose[0]-x)-HALF),
                          max(0,abs(pose[1]-y)-HALF)) for x,y in boxes)-RADIUS


def simulate(boxes, mode, seed):
    if mode not in MODES:
        raise ValueError(mode)
    agent = Trial()
    if mode != "snn":
        agent.preview = Baseline(mode)
    rng = np.random.default_rng(seed)
    pose = START
    minimum = math.inf
    for k in range(127):
        x,y,yaw = pose
        minimum = min(minimum,clearance(pose,boxes))
        if minimum<=0:
            outcome="CONTACT"
            break
        msg = scan(pose,boxes,k,rng.normal(0,.01,360))
        if k==0:
            left,front,right = sectors(msg)
        try:
            cmd = agent.update(msg,pose)
        except Abort as error:
            outcome = str(error)
            break
        if agent.phase=="FINISH":
            outcome="FINISH"
            break
        # EXP006C rotates or translates, never both in one interval.
        v,w = cmd["linear"],cmd["angular"]
        pose = (x+DT*v*math.cos(yaw),y+DT*v*math.sin(yaw),yaw+DT*w)
    else:
        raise RuntimeError("Missing terminal state")
    return dict(mode=mode,left_m=left,front_m=front,right_m=right,
                left_tick=latency(left),right_tick=latency(right),
                turn={0:"NONE",1:"LEFT",-1:"RIGHT"}[agent.direction],
                outcome=outcome,seconds=round(k*DT,1),min_gap_m=round(minimum,5),
                end_x=round(x,5),end_y=round(y,5))


def generate():
    rng = np.random.default_rng(SEED)
    for kind in TYPES:
        for rep in range(20):
            u,v = rng.random(2)
            for sign,side in [(1,"left"),(-1,"right")]:
                boxes = scene(kind,sign,u,v)
                seed = int(rng.integers(2**31))
                for mode in MODES:
                    yield dict(case=f"{kind}-{rep:02}-{side}",layout=kind,
                               side=side,box_x=boxes[1][0],box_y=boxes[1][1],
                               seed=seed,**simulate(boxes,mode,seed))


def summarize(rows):
    for layout in (*TYPES,"all"):
        group = [r for r in rows if layout in ("all",r["layout"])]
        ref = {r["case"]:r for r in group if r["mode"]=="snn"}
        for mode in MODES:
            g = [r for r in group if r["mode"]==mode]
            assert len(ref)==len(g)==len(set(r["case"] for r in g))
            for r in g:
                assert all(ref[r["case"]][p]==r[p] for p in ("left_m","front_m","right_m"))
            yield dict(layout=layout,mode=mode,n=len(g),
                       finished=sum(r["outcome"]=="FINISH" for r in g),
                       contacts=sum(r["outcome"]=="CONTACT" for r in g),
                       turned_away=sum(r["turn"]==("RIGHT" if r["side"]=="left" else "LEFT") for r in g),
                       differs_from_snn=sum(r["turn"]!=ref[r["case"]]["turn"] for r in g))


def write(path,rows):
    with path.open("w",newline="") as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


if __name__=="__main__":
    out=HERE/"results"
    out.mkdir(exist_ok=True)
    rows=list(generate())
    summary=list(summarize(rows))
    write(out/"trials.csv",rows)
    write(out/"summary.csv",summary)
    for r in summary:
        print(f"{r['layout']:7} {r['mode']:5}  finish {r['finished']:3}/{r['n']}  "
              f"contact {r['contacts']}  turns differing from SNN {r['differs_from_snn']}")
