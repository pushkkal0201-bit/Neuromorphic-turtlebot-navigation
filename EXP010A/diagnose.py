"""Replay incomplete dynamic trials and isolate the raw LiDAR stop condition."""
import csv
import numpy as np
from generalize import HERE,cases,simulate,h,old


def stops():
    with (HERE/"results/trials.csv").open(newline="") as f:
        failed={(int(r["seed"]),int(r["noise_cm"])):r for r in csv.DictReader(f)
                if r["mode"]=="dynamic" and r["outcome"]!="FINISH"}
    for case,boxes in cases():
        key=(case["seed"],case["noise_cm"])
        if key not in failed:
            continue
        noise=np.random.default_rng(key[0]).normal(0,key[1]/100,(127,360))
        last=[]
        def scan(k,pose):
            msg=h.b.scan(pose,boxes,k,noise[k])
            last[:]=[k,pose,msg]
            return msg
        result,_=simulate("dynamic",boxes,scan)
        if result["outcome"]!=failed[key]["outcome"] or result["seconds"]!=float(failed[key]["seconds"]):
            raise ValueError("Stop replay mismatch")
        k,pose,msg=last
        clean=h.b.scan(pose,boxes,k,np.zeros(360))
        yield dict(**case,outcome=result["outcome"],seconds=result["seconds"],
                   min_observed_m=round(min(msg.ranges),6),min_clean_m=round(min(clean.ranges),6),
                   disk_gap_m=round(h.b.clearance(pose,boxes),6))


if __name__=="__main__":
    rows=list(stops())
    if rows:
        old.prior.save(HERE/"results/stops.csv",rows)
    print(f"Replayed {len(rows)} incomplete dynamic cases.")
