"""EXP-006F. Offline angular sampling study, no ROS or velocity publisher."""
import csv
from functools import lru_cache
from math import cos, sin, radians, inf
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP006E"))
import run as encoding
from run import b

# Nested pairs. The first added pair targets the missed offset layouts.
PAIRS = (45, 30, 60, 75)
COUNTS = (3, 5, 7, 9)
NEW_SEED = 60607


def layouts():
    rng = np.random.default_rng(b.SEED)
    for kind in b.TYPES:
        for i in range(20):
            u, v = rng.random(2)
            for sign in (1, -1):
                yield "original", kind, i, sign, b.scene(kind, sign, u, v), int(rng.integers(2**31))
    rng = np.random.default_rng(NEW_SEED)
    for i in range(60):
        distance = rng.uniform(1.35, 2.85)
        angle = radians(rng.uniform(15, 80))
        for sign in (1, -1):
            boxes = ((1., 0.), (.2 + distance*cos(angle), sign*distance*sin(angle)))
            yield "new", "sweep", i, sign, boxes, int(rng.integers(2**31))


@lru_cache(None)
def indices(angle):
    return np.flatnonzero(abs((np.degrees(b.ANGLES)-angle+180)%360-180) <= 5)


def sample(msg, count):
    if count not in COUNTS or len(msg.ranges)!=360 or msg.angle_min!=0 or msg.angle_increment!=6.28/359:
        raise ValueError("Expected EXP006D geometry and 3, 5, 7 or 9 sectors")
    data = np.asarray(msg.ranges)
    if not np.all(np.isposinf(data) | ((data>=.12) & (data<=3.5))):
        raise ValueError("Invalid scan")
    data = np.minimum(data, 3.5)
    angles = [0] + [a for p in PAIRS[:count//2] for a in (p, -p)]
    return tuple(float(np.median(data[indices(a)])) for a in angles)


def choose(values):
    """Front, then interleaved left/right pairs. One shared span per frame."""
    if len(values) not in COUNTS or not all(.12<=x<=3.5 for x in values):
        raise ValueError("Bad sector vector")
    if not .54<=values[0]<=.76 or min(values[1:3])<=1:
        raise ValueError("Outside original ARM envelope")
    span = 2. if all(x==3.5 or x-b.RADIUS<=2 for x in values) else encoding.FULL
    ticks = [190 if x==3.5 else 10+round(179*max(0.,x-b.RADIUS)/span) for x in values]
    left, right = min(ticks[1::2]), min(ticks[2::2])
    brake = 0 if left>=right else 1
    outputs = [encoding.Motor().step([(ticks[0],16.)] if i==brake else []) for i in range(2)]
    if sum(map(len, outputs))!=1:
        raise RuntimeError("Unexpected motor response")
    return dict(turn="LEFT" if outputs[0] else "RIGHT", tied=left==right,
                left_tick=left, right_tick=right, span_m=span,
                events=len(ticks), motor_spikes=sum(map(len,outputs)),
                last_input_ms=max(ticks)/10)


class Committed(b.Baseline):
    def __init__(self, turn):
        super().__init__("raw")
        self.turn = turn

    def accept(self, msg):
        row = super().accept(msg)
        row["action"] = self.turn
        return row


def rollout(boxes, seed, turn):
    if turn not in ("LEFT", "RIGHT"):
        raise ValueError("Invalid turn")
    agent = b.Trial()
    agent.preview = Committed(turn)
    rng = np.random.default_rng(seed)
    pose, minimum = b.START, inf
    for k in range(127):
        minimum = min(minimum, b.clearance(pose, boxes))
        if minimum<=0:
            outcome = "CONTACT"
            break
        msg = b.scan(pose, boxes, k, rng.normal(0,.01,360))
        try:
            cmd = agent.update(msg, pose)
        except b.Abort as exc:
            outcome = str(exc)
            break
        if agent.phase=="FINISH":
            outcome = "FINISH"
            break
        x,y,yaw = pose
        step = b.DT*cmd["linear"]
        pose = (x+step*cos(yaw), y+step*sin(yaw), yaw+b.DT*cmd["angular"])
    else:
        raise RuntimeError("No terminal state")
    if agent.direction==0:
        raise RuntimeError(outcome)
    return dict(outcome=outcome, seconds=round(k*b.DT,1), min_gap_m=round(minimum,5))


def study():
    for split, kind, i, sign, boxes, seed in layouts():
        msg = b.scan(b.START, boxes, 0, np.random.default_rng(seed).normal(0,.01,360))
        values = sample(msg,9)
        baseline = encoding.decision(b.sectors(msg),"adaptive")
        branches = {}
        for n in COUNTS:
            choice = choose(values[:n])
            turn = choice["turn"]
            if n==3 and turn!=baseline["turn"]:
                raise RuntimeError("EXP006E control mismatch")
            if turn not in branches:
                branches[turn] = rollout(boxes, seed, turn)
            yield dict(split=split, layout=kind, pair=i, side="left" if sign>0 else "right",
                       box_x=boxes[1][0], box_y=boxes[1][1], seed=seed, sectors=n,
                       **choice, **branches[turn])


def summarize(rows):
    for split, kind in [("original", k) for k in (*b.TYPES, "all")]+[("new","sweep")]:
        group = [r for r in rows if r["split"]==split and kind in ("all",r["layout"])]
        for n in COUNTS:
            selected = [r for r in group if r["sectors"]==n]
            base = {r["seed"]:r["outcome"]=="FINISH" for r in group if r["sectors"]==3}
            done = [r["outcome"]=="FINISH" for r in selected]
            prior = [base[r["seed"]] for r in selected]
            yield dict(split=split,layout=kind,sectors=n,cases=len(done),finished=sum(done),
                       gained=sum(a and not p for a,p in zip(done,prior)),
                       lost=sum(p and not a for a,p in zip(done,prior)),
                       contacts=sum(r["outcome"]=="CONTACT" for r in selected),
                       ties=sum(r["tied"] for r in selected),
                       input_events=n,motor_spikes=1,
                       mean_last_input_ms=round(float(np.mean([r["last_input_ms"] for r in selected])),3))


def save(path, rows):
    with path.open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__=="__main__":
    out = HERE/"results"
    out.mkdir(exist_ok=True)
    print("Running paired offline trials...",flush=True)
    rows = list(study())
    table = list(summarize(rows))
    save(out/"trials.csv",rows)
    save(out/"summary.csv",table)
    for r in table:
        if r["layout"] in ("all","sweep"):
            print("{split:8} {sectors} sectors  {finished:3}/{cases}  +{gained} -{lost}  contacts {contacts}  ties {ties}".format(**r))
