"""EXP-008. Matched offline multi-obstacle trials. No ROS or robot commands."""
import csv
from math import cos, sin, radians, sqrt
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"EXP007"))
import study as prior
from study import h

FAMILIES = ("hidden", "asymmetric", "corridor")
MODES = ("fixed3", "fixed7", "selective", "wide_start", "path_gate")
SPLITS = {"pilot": (8001,3), "development": (8002,7), "test": (8031,10)}
NOISE = (0,1,3)


def polar(r,a):
    return (r*cos(radians(a)),r*sin(radians(a)))


def scene(family,rng):
    boxes = [(.8,0.)]
    if family=="hidden":
        # The visible 45-degree return is further than the off-axis obstacle.
        boxes += [polar(rng.uniform(2.55,3.1),rng.uniform(43,47)),
                  polar(rng.uniform(1.48,1.95),rng.choice([-30,-60])+rng.uniform(-2,2))]
    elif family=="asymmetric":
        boxes += [polar(rng.uniform(1.47,1.89),rng.uniform(38,52)),
                  polar(rng.uniform(1.75,2.85),rng.uniform(-65,-25))]
    elif family=="corridor":
        # Short diagonal channel along y=x. Two chains of overlapping squares.
        offset = rng.uniform(.49,.65)/sqrt(2)
        for sign in (-1,1):
            for u in (.93,1.20,1.47):
                boxes.append((u-sign*offset,u+sign*offset))
        boxes.append(polar(rng.uniform(1.50,1.85),rng.uniform(-48,-42)))
    else:
        raise ValueError(family)
    return tuple(boxes)


def cases(split):
    seed,count = SPLITS[split]
    rng = np.random.default_rng(seed)
    for family in FAMILIES:
        for pair in range(count):
            base = scene(family,rng)
            for sign in (1,-1):
                boxes = tuple((x,y*sign) for x,y in base)
                stream = int(rng.integers(2**31))
                for sigma in NOISE:
                    yield dict(split=split,family=family,pair=pair,mirror=sign,
                               noise_cm=sigma,seed=stream),boxes


def width(mode,phase,msg):
    if mode in ("wide_start","path_gate"):
        return 7 if phase=="ARM" else prior.width("selective",phase,msg)
    return prior.width(mode,phase,msg)


def margins(msg):
    """Distance to a candidate centreline using observed returns only."""
    r = np.asarray(msg.ranges)
    valid = np.isfinite(r)
    if not valid.any():
        return (3.5,3.5)
    angles = msg.angle_min+np.flatnonzero(valid)*msg.angle_increment
    x = r[valid]*np.cos(angles)-h.b.OFFSET
    y = r[valid]*np.sin(angles)
    def score(a):
        along = np.clip(x*cos(a)+y*sin(a),0,2.5)
        return float(np.min(np.hypot(x-along*cos(a),y-along*sin(a))))
    return score(.80),score(-.80)


def simulate(mode,boxes,scan):
    # EXP006H's ARM alignment check requires a single flank in Gazebo.
    # In this exact-pose simulator validate the start directly and reuse its selector.
    trial = h.Trial(30,3)
    trial.boxes = boxes
    msg = scan(0,(0.,0.,0.))
    values,_ = h.g.sectors(msg)
    n = width(mode,"ARM",msg)
    if min(msg.ranges)<.20 or h.b.clearance((0,0,0),boxes)<.06:
        raise ValueError("Invalid initial geometry")
    first = h.choose(values[:n])
    turn = first["turn"]
    if mode=="path_gate":
        left,right = margins(msg)
        if abs(left-right)>.04:
            turn = "LEFT" if left>right else "RIGHT"
    trial.sign = 1 if turn=="LEFT" else -1
    trial.phase = "TURN"
    inputs, motor, active = n,first["motor_spikes"],1
    minimum = float("inf")
    x=y=yaw=0.
    commands=[]
    for k in range(127):
        pose = (x,y,yaw)
        msg = scan(k,pose)
        trial.n = width(mode,trial.phase,msg)
        minimum = min(minimum,h.b.clearance(pose,boxes))
        try:
            row = trial.step(msg,pose)
        except h.Abort as exc:
            outcome = str(exc)
            break
        inputs += row["inputs"]
        active += int(row["inputs"]>0)
        motor += row["left_spikes"]+row["right_spikes"]
        v,w = row["linear"],row["angular"]
        commands.append((v,w))
        if trial.phase in h.TERMINAL:
            outcome = trial.phase
            break
        x += h.b.DT*v*cos(yaw)
        y += h.b.DT*v*sin(yaw)
        yaw += h.b.DT*w
    else:
        raise RuntimeError("No terminal state")
    return dict(mode=mode,initial=turn,override=turn!=first["turn"],initial_inputs=n,outcome=outcome,
                seconds=round(k*h.b.DT,1),gap_cm=round(100*minimum,5),active=active,
                inputs=inputs,motor=motor),commands


def paired(case,boxes):
    # Cache only identical times and poses within a case, never across cases.
    from functools import lru_cache
    noise = np.random.default_rng(case["seed"]).normal(0,case["noise_cm"]/100,(127,360))
    @lru_cache(None)
    def scan(k,pose):
        return h.b.scan(pose,boxes,k,noise[k])
    runs = {m:simulate(m,boxes,scan) for m in MODES}
    ref,cmd = runs["fixed7"]
    old = runs["selective"][0]
    for row,commands in runs.values():
        yield dict(**case,**row,same_turn=row["initial"]==ref["initial"],
                   same_commands=commands==cmd and row["outcome"]==ref["outcome"],
                   gained=row["outcome"]=="FINISH" and old["outcome"]!="FINISH",
                   lost=row["outcome"]!="FINISH" and old["outcome"]=="FINISH")
    scan.cache_clear()


def summarize(rows):
    for split in SPLITS:
        for family,sigma in [("all","all"),*((f,"all") for f in FAMILIES),
                              *(("all",n) for n in NOISE)]:
            selected = [r for r in rows if r["split"]==split and family in ("all",r["family"])
                        and sigma in ("all",r["noise_cm"])]
            ref = sum(r["inputs"] for r in selected if r["mode"]=="fixed7")
            for m in MODES:
                group = [r for r in selected if r["mode"]==m]
                def total(key):
                    return sum(r[key] for r in group)
                yield dict(split=split,family=family,noise_cm=sigma,mode=m,n=len(group),
                           overrides=total("override"),finished=sum(r["outcome"]=="FINISH" for r in group),
                           gained_vs_selective=total("gained"),lost_vs_selective=total("lost"),
                           same_turn_as_7=total("same_turn"),same_commands_as_7=total("same_commands"),
                           mean_min_gap_cm=round(total("gap_cm")/len(group),3),
                           inputs=total("inputs"),motor=total("motor"),
                           events_per_active=round(total("inputs")/total("active"),3),
                           saved_vs_7_pct=round(100*(1-total("inputs")/ref),3))


if __name__=="__main__":
    out = HERE/"results"
    out.mkdir(exist_ok=True)
    rows=[]
    for split in SPLITS:
        batch=list(cases(split))
        for i,(case,boxes) in enumerate(batch,1):
            rows.extend(paired(case,boxes))
            if i%18==0:
                print(f"{split} {i}/{len(batch)}",flush=True)
    table=list(summarize(rows))
    prior.save(out/"trials.csv",rows)
    prior.save(out/"summary.csv",table)
    for r in table:
        if r["family"]==r["noise_cm"]=="all":
            print("{split:7} {mode:10} finish {finished}/{n} | same commands as 7: {same_commands_as_7}/{n} | input events {inputs} | saved {saved_vs_7_pct}%".format(**r))
