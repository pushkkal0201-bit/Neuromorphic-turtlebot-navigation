"""Causal, offline ablation on the frozen EXP-021 and EXP-022 grids."""
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP022"))
import history022 as h

a, io = h.a, h.io
METHODS = ("fixed", "adaptive", "gated", "fast", "approach")


def neighbours(mask):
    return sum(np.roll(mask, j, axis=1).astype(np.int8) for j in range(-3, 4))


def detect(x, t):
    """Run all five variants with independent voltage and reset state."""
    x, t = np.asarray(x, float), np.asarray(t, float)
    io.validate(x, t)
    if len(t) < 2 or x.shape[1] != 360 or not np.allclose(np.diff(t), t[1]-t[0], rtol=0, atol=1e-9):
        raise ValueError("Expected uniform timestamps and 360 rays")
    dt = t[1]-t[0]
    radius = round(60*dt)
    hit = x < io.LIMIT
    drive = hit * (1 + .2*(neighbours(hit)-1))
    # A spatially coherent approach or repeat evidence on the same ray
    # releases the high threshold for this scan only.
    falling = np.zeros_like(hit)
    falling[1:] = hit[1:] & np.isfinite(x[:-1]) & (x[1:] + .002 <= x[:-1])
    release = neighbours(falling) >= 3
    release[1:] |= hit[1:] & hit[:-1]
    v = np.zeros((len(METHODS),360))
    spikes = np.zeros((len(METHODS), *hit.shape), bool)
    slow, fast = np.zeros(360), np.zeros(360)
    retain, decay = np.exp(-dt/.4), np.exp(-dt/.1)
    level = np.full_like(v, io.THRESHOLD)
    for k in range(len(t)):
        if k:
            adjacent = a.s.m.pool(v*hit[k-1], radius)
            v = np.where(hit[k], np.maximum(v, adjacent), v)
            v *= np.exp(-(t[k]-t[k-1])/io.TAU)
        v += drive[k]
        level[1:3] = a.threshold(slow, x[k])
        level[3:] = a.threshold(fast, x[k])
        level[4,release[k]] = io.THRESHOLD
        fired = v >= level
        fired[2:] &= hit[k]
        spikes[:,k] = fired
        v[fired] = 0
        band = (x[k] >= io.LIMIT) & (x[k] < .26)
        slow = retain*slow + (1-retain)*band
        fast = np.where(band, retain*fast+(1-retain), decay*fast)
    return dict(zip(METHODS, spikes))


def evaluate(dataset, index, c, gap):
    if dataset == "021":
        x,t,truth,owner = a.s.scene(**c)
        group = "stress"
    else:
        x,t,positive = h.scene(c,gap)
        truth = positive[None,:]
        owner = np.zeros_like(x, int)
        group = gap
    clear = ~truth.any(axis=0)
    for method, mask in detect(x,t).items():
        delays = []
        for i,active in enumerate(truth):
            fired = np.flatnonzero(active & (mask & (owner==i)).any(axis=1))
            delays.append(str((fired[0]-np.argmax(active))*1000//c["hz"]) if fired.size else "-")
        unsupported = mask & ~(x < io.LIMIT)
        yield dict(dataset=dataset, case=index, group=group, method=method,
                   sampled=int(truth.any(axis=1).sum()), delays="|".join(delays),
                   clear=int(clear.sum()), false=int((clear & mask.any(axis=1)).sum()),
                   unsupported_clear=int((clear & mask.any(axis=1) & ~(x<io.LIMIT).any(axis=1)).sum()),
                   unsupported_beams=int(unsupported.sum()), events=int(mask.sum()))


def trials():
    for dataset, cases, gaps in (("021",a.cases(),[None]), ("022",h.cases(),h.GAPS)):
        for i,c in enumerate(cases):
            for gap in gaps:
                yield from evaluate(dataset,i,c,gap)
            if (i+1) % (432 if dataset=="021" else 108) == 0:
                print("EXP-"+dataset, i+1, "cases", flush=True)


def summarize(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["group"],r["method"]),[]).append(r)
    for (group,method), data in groups.items():
        def total(k):
            return sum(r[k] for r in data)
        def times(name):
            return [int(x) if x!="-" else "" for r in groups[group,name] for x in r["delays"].split("|")]
        current = times(method)
        def paired(other):
            return [h.outcome(x,y) for x,y in zip(times(other),current)]
        fixed, old = paired("fixed"), paired("adaptive")
        yield dict(group=group, method=method, sampled=total("sampled"),
                   hits=len(current)-current.count(""), false=total("false"), clear=total("clear"),
                   lost_fixed=fixed.count("lost"), gained_fixed=fixed.count("gained"),
                   later_fixed=fixed.count("later"), earlier_fixed=fixed.count("earlier"),
                   lost_old=old.count("lost"), gained_old=old.count("gained"),
                   unsupported_clear=total("unsupported_clear"),
                   unsupported_beams=total("unsupported_beams"), events=total("events"))


def main():
    rows = list(trials())
    summary = list(summarize(rows))
    io.save(HERE/"results/trials.csv",rows)
    io.save(HERE/"results/summary.csv",summary)
    for r in summary:
        print("{group:8} {method:9} {hits}/{sampled} | false {false}/{clear} | "
              "lost vs fixed {lost_fixed} | later {later_fixed} | unsupported beams {unsupported_beams}".format(**r))


if __name__ == "__main__":
    main()
