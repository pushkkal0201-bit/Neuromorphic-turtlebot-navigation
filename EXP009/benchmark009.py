"""Paired benchmark with a small development split and a separate test seed."""
from functools import lru_cache
import numpy as np
from navigation import HERE,MODES,simulate,h,old

SPLITS={"development":(9001,2),"test":(91377,10)}


def cases(split):
    seed,n=SPLITS[split]
    rng=np.random.default_rng(seed)
    for family in old.FAMILIES:
        for pair in range(n):
            base=old.scene(family,rng)
            for sign in (1,-1):
                boxes=tuple((x,y*sign) for x,y in base)
                stream=int(rng.integers(2**31))
                for sigma in old.NOISE:
                    yield dict(split=split,family=family,pair=pair,mirror=sign,
                               noise_cm=sigma,seed=stream),boxes


def paired(case,boxes):
    noise=np.random.default_rng(case["seed"]).normal(0,case["noise_cm"]/100,(127,360))
    @lru_cache(None)
    def scan(k,pose):
        return h.b.scan(pose,boxes,k,noise[k])
    runs={m:simulate(m,boxes,scan)[0] for m in MODES}
    for r in runs.values():
        row=dict(**case,**r)
        for m in MODES[:-1]:
            ref=runs[m]["outcome"]=="FINISH"
            done=r["outcome"]=="FINISH"
            row["gain_"+m]=int(done and not ref)
            row["loss_"+m]=int(ref and not done)
        yield row
    scan.cache_clear()


def summarize(rows):
    for split in SPLITS:
        for family,sigma in [("all","all"),*((f,"all") for f in old.FAMILIES),
                              *(("all",s) for s in old.NOISE)]:
            subset=[r for r in rows if r["split"]==split and family in ("all",r["family"])
                    and sigma in ("all",r["noise_cm"])]
            for mode in MODES:
                group=[r for r in subset if r["mode"]==mode]
                if not group:
                    continue
                def total(k):
                    return sum(r[k] for r in group)
                yield dict(split=split,family=family,noise_cm=sigma,mode=mode,n=len(group),
                           finished=sum(r["outcome"]=="FINISH" for r in group),
                           close=sum(r["outcome"]=="CLOSE_STOP" for r in group),
                           blocked=sum(r["outcome"]=="BLOCKED" for r in group),
                           mean_gap_cm=round(total("gap_cm")/len(group),3),
                           inputs=total("inputs"),events_per_active=round(total("inputs")/total("active"),3),
                           motor=total("motor"),flips=total("flipped"),changes=total("changes"),
                           **{k:total(k) for k in group[0] if k.startswith(("gain_","loss_"))})


if __name__=="__main__":
    out=HERE/"results"
    out.mkdir(exist_ok=True)
    rows=[]
    for split in SPLITS:
        batch=list(cases(split))
        for i,(case,boxes) in enumerate(batch,1):
            rows.extend(paired(case,boxes))
            if i%18==0:
                print(f"{split} {i}/{len(batch)}",flush=True)
    table=list(summarize(rows))
    old.prior.save(out/"trials.csv",rows)
    old.prior.save(out/"summary.csv",table)
    for r in table:
        if r["family"]==r["noise_cm"]=="all":
            print("{split:11} {mode:10} finish {finished}/{n} | inputs {inputs} | mean gap {mean_gap_cm} cm | flips {flips}".format(**r))
