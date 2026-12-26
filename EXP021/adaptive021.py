"""Offline threshold comparison on fresh EXP-020 seeds."""
from pathlib import Path
from time import perf_counter_ns
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP020"))
import stress020 as s

METHODS = ("motion_lif", "high", "adaptive", "motion_pair")
HIGH = 2.05


def cases():
    for c in s.cases():
        yield dict(c, seed=c["seed"] + 24)


def threshold(history, scan):
    return np.where((history >= .35) & (scan >= .18), HIGH, s.io.THRESHOLD)


def detect(x, t, method):
    if method in ("motion_lif", "motion_pair"):
        return s.m.detect(x, t, method)
    x, t = np.asarray(x, float), np.asarray(t, float)
    s.io.validate(x, t)
    if method not in ("adaptive", "high", "control") or len(t) < 2 or x.shape[1] != 360:
        raise ValueError("Invalid detector or scan shape")
    dt = t[1]-t[0]
    if not np.allclose(np.diff(t), dt, atol=1e-9, rtol=0):
        raise ValueError("Uniform timestamps required")
    radius = int(round(60*dt))
    hit = x < s.io.LIMIT
    count = sum(np.roll(hit, j, axis=1).astype(np.int8) for j in range(-3, 4))
    drive = hit * (1.0 + .2*(count-1))
    v, history = np.zeros(360), np.zeros(360)
    retain = np.exp(-dt/.4)
    result = np.zeros_like(hit)
    level = HIGH if method == "high" else s.io.THRESHOLD
    for k in range(len(t)):
        if k:
            if radius:
                adjacent = s.m.pool(v * hit[k-1], radius)
                v = np.where(hit[k], np.maximum(v, adjacent), v)
            v *= np.exp(-(t[k]-t[k-1])/s.io.TAU)
        v += drive[k]
        if method == "adaptive":
            level = threshold(history, x[k])
            # Only earlier near-boundary returns affect this scan's threshold.
            history = retain*history + (1-retain)*((x[k] >= s.io.LIMIT) & (x[k] < .26))
        result[k] = v >= level
        v[result[k]] = 0
    return result


def evaluate(c):
    x, t, truth, owner = s.scene(**c)
    for method in METHODS:
        mask = detect(x, t, method)
        r = s.score(mask, t, truth, owner)
        ids = [str(i) for i, active in enumerate(truth)
               if (mask[active] & (owner[active] == i)).any()]
        yield dict(**c, method=method, **r, hit_ids="|".join(ids))


def strata(rows):
    groups = {}
    for r in rows:
        seed = r["seed"]
        # Recover sampled target IDs from geometry once per layout and rate.
        key = (r["path"], seed, r["hz"])
        if key not in groups:
            truth = s.scene(r["path"], 0, r["hz"], "clean", seed)[2]
            groups[key] = np.flatnonzero(truth.any(axis=1))
    totals = {}
    for r in rows:
        seed = r["seed"]
        for i in groups[r["path"], seed, r["hz"]]:
            for axis, value in (("mm", (6, 14, 28)[(seed+i)%3]),
                                ("m_s", (.055, .26, .83, 1.1)[(seed//3+2*i)%4])):
                pair = totals.setdefault((axis, value, r["method"]), [0, 0])
                pair[0] += 1
                pair[1] += int(str(i) in r["hit_ids"].split("|"))
    return [dict(axis=a, value=v, method=m, sampled=n, hits=h)
            for (a,v,m),(n,h) in totals.items()]


def timings():
    batch = [s.scene("simultaneous", 1, hz, "both", seed)[:2]
             for hz in (5, 10, 20) for seed in range(24, 28)]
    scans = sum(len(t) for x,t in batch)
    times = {name: [] for name in METHODS}
    for i in range(5):
        for name in METHODS[i:] + METHODS[:i]:
            start = perf_counter_ns()
            for x,t in batch:
                detect(x, t, name)
            elapsed = perf_counter_ns() - start
            if i:
                times[name].append(elapsed / (1000*scans))
    return [dict(method=k, median_us_per_scan=round(float(np.median(v)), 3))
            for k,v in times.items()]


def main():
    rows = []
    for i,c in enumerate(cases(), 1):
        rows.extend(evaluate(c))
        if i % 288 == 0:
            print(i, "episodes complete", flush=True)
    summary = list(s.summarize(rows))
    timing = timings()
    for name, data in (("trials", rows), ("summary", summary), ("targets", strata(rows)),
                       ("timing", timing)):
        s.io.save(HERE / f"results/{name}.csv", data)
    for r in summary:
        if r["axis"] == "all" or (r["axis"], r["value"]) == ("clutter_condition", "1_both"):
            print("{value:7} {method:12} hits {hits}/{sampled} | false {false}/{clear} "
                  "| median {median_ms} ms | events {events}".format(**r))
    for r in timing:
        print("{method:12} {median_us_per_scan} us/scan".format(**r))


if __name__ == "__main__":
    main()
