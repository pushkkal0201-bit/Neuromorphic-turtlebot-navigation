"""Synthetic multi-target stress test. No ROS or motion commands."""
from pathlib import Path
from itertools import product
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP019"))
import motion019 as m

io = m.b.io
PATHS = ("single", "simultaneous", "staggered")
CONDITIONS = ("clean", "noise", "drop", "both")
AXES = ("path", "clutter", "hz", "condition", "seed")
T = np.arange(81) / 20


def cases():
    for values in product(PATHS, (0, 1), (5, 10, 20), CONDITIONS, range(24)):
        yield dict(zip(AXES, values))


def ranges(x, y, radius, u, v):
    x, y = np.asarray(x).reshape(-1, 1), np.asarray(y).reshape(-1, 1)
    along = x*u + y*v
    disc = radius**2 - (x*v - y*u)**2
    near = along - np.sqrt(np.maximum(disc, 0))
    return np.where((disc >= 0) & (near > 0) & (near <= 3.5), near, np.inf)


def scene(path, clutter, hz, condition, seed):
    if path not in PATHS or condition not in CONDITIONS or hz not in (5, 10, 20):
        raise ValueError("Invalid design")
    rng = np.random.default_rng([20026, seed])
    a = np.deg2rad(np.arange(360)) - rng.uniform(0, 2*np.pi)
    u, v = np.cos(a), np.sin(a)
    center = 2 + rng.uniform(-.1, .1)
    objects, truth = [], []
    for i in range(1 if path == "single" else 2):
        radius = (.003, .007, .014)[(seed+i) % 3]
        speed = (.055, .26, .83, 1.1)[(seed//3 + 2*i) % 4]
        sign = 1 if i == 0 else -1
        x = sign * (rng.uniform(.165, .193) + radius)
        y = sign * speed * (T - center - (.65 if path == "staggered" and i else 0))
        objects.append(ranges(x, y, radius, u, v))
        truth.append(np.hypot(x, y) - radius < io.LIMIT)
    if clutter:
        for sign in (-1, 1):
            for x in (-.105, -.035, .035, .105):
                objects.append(np.broadcast_to(ranges(x, sign*rng.uniform(.233, .305),
                                                       .015, u, v), (len(T), 360)))
    # Assign each beam to the closest surface before adding measurement errors.
    clean = np.min(objects, axis=0)
    owner = np.argmin(objects, axis=0)
    x = clean.copy()
    if condition in ("noise", "both"):
        x += np.random.default_rng([20027, seed]).normal(0, .02, x.shape)
        x = np.maximum(x, .12)
        x[x > 3.5] = np.inf
    if condition in ("drop", "both"):
        x[np.random.default_rng([20028, seed]).random(x.shape) < .2] = np.inf
    owner[~np.isfinite(x)] = -1
    step = 20 // hz
    return x[::step], T[::step], np.array(truth)[:, ::step], owner[::step]


def score(mask, t, truth, owner):
    clear = ~truth.any(axis=0)
    sampled = visible = hits = 0
    delays = []
    for i, positive in enumerate(truth):
        pos = np.flatnonzero(positive)
        if not pos.size:
            continue
        sampled += 1
        own = owner == i
        visible += int(own[pos].any())
        fired = np.flatnonzero((mask & own).any(axis=1) & positive)
        if fired.size:
            hits += 1
            delays.append(round(1000*(t[fired[0]] - t[pos[0]])))
    return dict(targets=len(truth), sampled=sampled, visible=visible, hits=hits,
                clear=int(clear.sum()), false=int((clear & mask.any(axis=1)).sum()),
                events=int(mask.sum()), delays="|".join(map(str, delays)))


def evaluate(case):
    x, t, truth, owner = scene(**case)
    for method in m.METHODS:
        mask = m.detect(x, t, method)
        yield dict(**case, method=method, **score(mask, t, truth, owner))


def summarize(rows):
    groups = {}
    for r in rows:
        for axis in ("all", *AXES[:-1], "clutter_condition", "diameter_group"):
            if axis == "clutter_condition":
                value = f"{r['clutter']}_{r['condition']}"
            elif axis == "diameter_group":
                if r["path"] != "single":
                    continue
                value = (6, 14, 28)[r["seed"] % 3]
            else:
                value = r.get(axis, "all")
            groups.setdefault((axis, value, r["method"]), []).append(r)
    for (axis, value, method), group in groups.items():
        def total(k):
            return sum(r[k] for r in group)
        delays = [int(v) for r in group for v in r["delays"].split("|") if v]
        yield dict(axis=axis, value=value, method=method, episodes=len(group),
                   targets=total("targets"), sampled=total("sampled"), visible=total("visible"),
                   hits=total("hits"), recall_pct=round(100*total("hits")/total("sampled"), 3),
                   false=total("false"), clear=total("clear"),
                   false_pct=round(100*total("false")/total("clear"), 3),
                   median_ms=float(np.median(delays)) if delays else "", events=total("events"))


def main():
    rows = []
    for i, case in enumerate(cases(), 1):
        rows.extend(evaluate(case))
        if i % 288 == 0:
            print(i, "episodes complete", flush=True)
    summary = list(summarize(rows))
    io.save(HERE / "results/trials.csv", rows)
    io.save(HERE / "results/summary.csv", summary)
    for r in summary:
        if r["axis"] == "all" or (r["axis"], r["value"]) == ("clutter_condition", "1_both"):
            print("{value:7} {method:13} detected {hits}/{sampled} | false {false}/{clear} "
                  "| median {median_ms} ms | events {events}".format(**r))


if __name__ == "__main__":
    main()
