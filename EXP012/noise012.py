"""Offline steering ablation. Never filter the stop channel."""
from collections import deque
from functools import lru_cache
from pathlib import Path
from statistics import mean, median
import sys
from math import cos, sin
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"EXP011"))
import paired as prev
from navigation import h, old, Planner, scores, width

MODES = ("hybrid", "instant", "median", "spike")
LEVELS = (0, 1, 3, 4)
SEED = 120026
ANGLE = np.degrees(h.b.ANGLES)
MASKS = ((ANGLE >= 35) & (ANGLE <= 100), (ANGLE >= 260) & (ANGLE <= 325))


def cases():
    for c, boxes in prev.cases():
        if c["family"] == "corridor":
            yield dict(c, split="replay"), boxes
    rng = np.random.default_rng(SEED)
    for layout in range(6):
        base = prev.design.geometry("corridor", rng)
        for sign in (1, -1):
            boxes = tuple((x,y*sign) for x,y in base)
            for sigma in LEVELS:
                for repeat in range(2 if sigma else 1):
                    yield dict(family="corridor", layout=layout, mirror=sign, noise_cm=sigma,
                               repeat=repeat, seed=int(rng.integers(2**31)), split="fresh"), boxes


class Reflex:
    """Compare matched side evidence using immediate, median or leaky integration."""
    def __init__(self, mode):
        if mode not in MODES[1:]:
            raise ValueError(mode)
        self.mode = mode
        self.history = deque(maxlen=3)
        self.voltage = np.zeros(2)
        self.frames = self.events = self.spikes = self.actions = 0

    def update(self, sides):
        self.frames += 1
        self.history.append(sides)
        if self.mode == "median":
            sides = tuple(median(col) for col in zip(*self.history))
        # Only centre between two nearby walls. A tighter side triggers earlier
        # steering as their combined clearance decreases.
        left, right = sides
        delta = left-right
        threshold = .04 if left+right < .8 else .075
        active = max(sides) < .6 and abs(delta) > threshold
        flags = np.array([active and delta > 0, active and delta < 0])
        if self.mode == "spike":
            self.events += int(flags.sum())
            self.voltage = .6*self.voltage + flags
            fired = self.voltage >= 1.5
            self.voltage[fired] = 0.
            self.spikes += int(fired.sum())
            flags = fired
        self.actions += int(flags.sum())
        return .16*(int(flags[0])-int(flags[1]))

    def steer(self, msg):
        raw = np.minimum(msg.ranges, 3.5)
        return self.update(tuple(float(np.percentile(raw[m], 10)) for m in MASKS))


def run(mode, boxes, sensor):
    if mode not in MODES:
        raise ValueError(mode)
    reflex = None if mode == "hybrid" else Reflex(mode)
    result, commands = simulate(boxes, sensor, reflex)
    return dict(mode=mode, outcome=result["outcome"], gap_cm=result["gap_cm"],
                path_m=round(sum(abs(v)*h.b.DT for v,_ in commands),6),
                inputs=result["inputs"], motor=result["motor"],
                extra_inputs=reflex.events if reflex else 0,
                extra_spikes=reflex.spikes if reflex else 0,
                corrections=reflex.actions if reflex else 0)


def simulate(boxes, sensor, reflex):
    """EXP009 dynamic loop with one optional bias after the raw PASS check."""
    scan = sensor
    msg=scan(0,(0.,0.,0.))
    values,_=h.g.sectors(msg)
    first=h.choose(values)
    left,right=old.margins(msg)
    turn=first["turn"] if abs(left-right)<=.04 else ("LEFT" if left>right else "RIGHT")
    planner=Planner("dynamic",1 if turn=="LEFT" else -1)
    trial=h.Trial(30,7)
    trial.phase="TURN"
    trial.boxes=boxes
    inputs,motor=7,first["motor_spikes"]
    minimum=float("inf")
    commands=[]
    x=y=yaw=0.
    hold=0
    for k in range(127):
        pose=(x,y,yaw)
        msg=scan(k,pose)
        minimum=min(minimum,h.b.clearance(pose,boxes))
        passing=trial.phase in ("SETTLE","PASS")
        if k in (0, 1) or passing:
            planner.update(scores(msg,pose),k,passing)
        if passing:
            hold=3 if width(msg)==7 else max(0,hold-1)
        trial.n=7 if hold else 3
        trial.sign=planner.sign
        try:
            row=trial.step(msg,pose)
        except h.Abort as exc:
            outcome=str(exc)
            break
        inputs+=row["inputs"]
        motor+=row["left_spikes"]+row["right_spikes"]
        v,w=row["linear"],row["angular"]
        if trial.phase=="PASS":
            brake=.12*(row["left_spikes"]-row["right_spikes"])
            bias = reflex.steer(msg) if reflex else 0.
            w=max(-.20,min(.20,.9*(planner.target-yaw)+brake+bias))
        commands.append((v,w))
        if trial.phase in h.TERMINAL:
            outcome=trial.phase
            break
        x+=h.b.DT*v*cos(yaw)
        y+=h.b.DT*v*sin(yaw)
        yaw+=h.b.DT*w
    else:
        raise RuntimeError("Unterminated trial")
    return dict(outcome=outcome, gap_cm=round(100*minimum,5),
                inputs=inputs, motor=motor), commands


def evaluate(item):
    case, boxes = item
    noise = np.random.default_rng(case["seed"]).normal(0,case["noise_cm"]/100,(127,360))

    @lru_cache(None)
    def sensor(k, xyz):
        return h.b.scan(xyz, boxes, k, noise[k])

    return [dict(**case, **run(mode, boxes, sensor)) for mode in MODES]


def summarize(rows):
    for split in ("replay","fresh"):
        for level in ("all", *LEVELS):
            group = [r for r in rows if r["split"] == split and level in ("all", r["noise_cm"])]
            if not group:
                continue
            baseline = {r["seed"]:r["outcome"]=="FINISH" for r in group if r["mode"]=="hybrid"}
            for mode in MODES:
                sub = [r for r in group if r["mode"]==mode]
                wins = [r for r in sub if r["outcome"]=="FINISH"]
                yield dict(split=split,noise_cm=level,mode=mode,n=len(sub),finish=len(wins),
                           gained=sum(not baseline[r["seed"]] for r in wins),
                           lost=sum(baseline[r["seed"]] and r["outcome"]!="FINISH" for r in sub),
                           close=sum(r["outcome"]=="CLOSE_STOP" for r in sub),
                           overlap=sum(r["outcome"]=="OVERLAP_PROXY" for r in sub),
                           mean_min_gap_cm=round(mean(r["gap_cm"] for r in sub),4),
                           finish_path_m=round(mean(r["path_m"] for r in wins),4) if wins else "",
                           **{k:sum(r[k] for r in sub) for k in
                              ("inputs","motor","extra_inputs","extra_spikes","corrections")})


def main(workers=1):
    from multiprocessing import Pool
    rows = []
    with Pool(workers) as pool:
        for i, group in enumerate(pool.imap(evaluate,cases()),1):
            rows.extend(group)
            if i%12==0:
                print(i,"paired cases",flush=True)
    folder = HERE/"results"
    folder.mkdir(exist_ok=True)
    summary = list(summarize(rows))
    prev.save(folder/"trials.csv",rows)
    prev.save(folder/"summary.csv",summary)
    for r in summary:
        if r["noise_cm"]=="all":
            print("{split} {mode:8} finish {finish}/{n} | +{gained} -{lost} | close {close} | overlap {overlap}".format(**r))


if __name__=="__main__":
    main()
