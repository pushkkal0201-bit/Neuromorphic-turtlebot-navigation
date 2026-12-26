"""EXP010A. Frozen EXP009 policies on new static worlds. No ROS."""
import csv
from functools import lru_cache
from math import sqrt
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"EXP009"))
import benchmark009 as prev
from navigation import simulate,h,old

SEED=100126
FAMILIES=("shifted","staggered","funnel","corridor")
MODES=("path_gate","same_side","dynamic")
NOISE=(0,1,3)
PAIRS=8
# Original experiment pair, mirror and noise. Never counted as new trials.
LOSSES={(1,1,3),(1,-1,0),(1,-1,1),(4,1,0),(4,1,1)}


def geometry(family,rng):
    if family=="corridor":
        return old.scene("corridor",rng)
    if family=="shifted":
        # Move the front obstacle off centre, preserving the start envelope.
        return ((rng.uniform(.78,.82),rng.uniform(.035,.085)),
                old.polar(rng.uniform(1.50,2.05),rng.uniform(28,58)),
                old.polar(rng.uniform(2.35,3.0),rng.uniform(-66,-33)))
    if family=="staggered":
        return ((.8,0.),old.polar(rng.uniform(1.5,1.8),rng.uniform(47,59)),
                old.polar(rng.uniform(2.05,2.55),rng.uniform(-38,-24)),
                old.polar(rng.uniform(2.35,2.85),rng.uniform(-72,-60)))
    if family!="funnel":
        raise ValueError(family)
    width=rng.uniform(.48,.61)
    boxes=[(.8,0.),old.polar(rng.uniform(1.55,1.95),rng.uniform(-52,-38))]
    for i,u in enumerate((.94,1.18,1.42)):
        delta=(width+.08*(2-i))/sqrt(2)
        boxes.extend(((u-delta,u+delta),(u+delta,u-delta)))
    return tuple(boxes)


def cases():
    rng=np.random.default_rng(SEED)
    for family in FAMILIES:
        for pair in range(PAIRS):
            base=geometry(family,rng)
            for mirror in (1,-1):
                boxes=tuple((x,mirror*y) for x,y in base)
                stream=int(rng.integers(2**31))
                for sigma in NOISE:
                    yield dict(family=family,pair=pair,mirror=mirror,noise_cm=sigma,seed=stream),boxes


def evaluate(case,boxes,modes=MODES):
    noise=np.random.default_rng(case["seed"]).normal(0,case["noise_cm"]/100,(127,360))
    @lru_cache(None)
    def shared(k,pose):
        return h.b.scan(pose,boxes,k,noise[k])
    for mode in modes:
        last=[]
        def observe(k,pose):
            msg=shared(k,pose)
            last[:]=[msg,pose]
            return msg
        result,_=simulate(mode,boxes,observe)
        msg,(x,y,yaw)=last
        front=h.g.sectors(msg)[0][0]
        flags=[]
        if result["outcome"]=="BLOCKED":
            if front<.8:
                flags.append("front")
            if not .65<=abs(yaw)<=1.08:
                flags.append("heading")
        yield dict(**case,**result,end_x=round(x,5),end_y=round(y,5),
                   end_yaw=round(yaw,5),end_front=round(front,5),blocked_by="+".join(flags))
    shared.cache_clear()


def audit():
    rows=[]
    for c,boxes in prev.cases("test"):
        if c["family"]=="corridor" and (c["pair"],c["mirror"],c["noise_cm"]) in LOSSES:
            ref,dyn=evaluate(c,boxes,("path_gate","dynamic"))
            if ref["outcome"]!="FINISH" or dyn["outcome"]!="BLOCKED":
                raise ValueError("Historical pair failed reproduction")
            rows.extend((ref,dyn))
    if len(rows)!=10:
        raise ValueError("Incomplete corridor audit")
    return rows


def summary(rows):
    for family,noise in [("all","all"),*((f,"all") for f in FAMILIES),
                         *(("all",n) for n in NOISE),("novel","all")]:
        subset=[r for r in rows if (family in ("all",r["family"]) or
                (family=="novel" and r["family"]!="corridor")) and noise in ("all",r["noise_cm"])]
        def key(r):
            return (r["seed"],r["noise_cm"])
        base={key(r):r["outcome"]=="FINISH" for r in subset if r["mode"]=="path_gate"}
        for mode in MODES:
            g=[r for r in subset if r["mode"]==mode]
            finished=[r["outcome"]=="FINISH" for r in g]
            changes=[int(done)-int(base[key(r)]) for r,done in zip(g,finished)]
            def total(k):
                return sum(r[k] for r in g)
            yield dict(family=family,noise_cm=noise,mode=mode,n=len(g),finished=sum(finished),
                       gains=changes.count(1),losses=changes.count(-1),
                       blocked=sum(r["outcome"]=="BLOCKED" for r in g),
                       close=sum(r["outcome"]=="CLOSE_STOP" for r in g),
                       flips=total("flipped"),inputs=total("inputs"),motor=total("motor"),
                       events_per_frame=round(total("inputs")/total("active"),4),
                       mean_min_gap_cm=round(total("gap_cm")/len(g),4))


if __name__=="__main__":
    out=HERE/"results"
    out.mkdir(exist_ok=True)
    history=audit()
    old.prior.save(out/"audit.csv",history)
    print("Reproduced five earlier corridor regressions.",flush=True)
    batch=list(cases())
    rows=[]
    for i,(c,boxes) in enumerate(batch,1):
        rows.extend(evaluate(c,boxes))
        if i%12==0:
            print(f"{i}/{len(batch)} paired cases",flush=True)
    table=list(summary(rows))
    old.prior.save(out/"trials.csv",rows)
    old.prior.save(out/"summary.csv",table)
    for r in table:
        if r["family"] in ("novel","all") and r["noise_cm"]=="all":
            print("{family:6} {mode:10} {finished}/{n}  +{gains} -{losses}  inputs {inputs}".format(**r))
