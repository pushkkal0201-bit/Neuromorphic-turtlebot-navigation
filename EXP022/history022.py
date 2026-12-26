"""Offline counterfactual replay of identical returns following different histories."""
from itertools import product
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP021"))
import adaptive021 as a

io = a.s.io
AXES = ("diameter_mm", "hz", "speed", "nearest_cm", "noise_cm", "phase")
GAPS = ("blank", "gap_0", "gap_200", "gap_600")


def cases():
    for vals in product((6, 14, 28), (5, 10, 20), (.05, .18, .4),
                        (16, 19), (0, 1), range(4)):
        yield dict(zip(AXES, vals))


def scene(c, history):
    """Target becomes visible at t=0, shortly before crossing the 20 cm boundary."""
    if history not in GAPS:
        raise ValueError("Unknown history")
    hz, phase = c["hz"], c["phase"]
    ticks = np.arange(-2*hz, 2*hz+1)
    t = ticks / hz
    x = np.full((len(t), 360), np.inf)
    if history != "blank":
        gap = int(history.split("_")[1]) * hz // 1000
        x[ticks < -gap, :10] = .23
        x[ticks < -gap, -9:] = .23
    # Use the same physical trajectory and noisy returns at shared scan times.
    post = np.arange(41)/20
    speed = c["speed"]
    closest = c["nearest_cm"]/100
    entry = (phase+.5)*.05
    surface = closest + speed*np.abs(post-entry-(.20-closest)/speed)
    radius = c["diameter_mm"]/2000
    angle = np.deg2rad(np.arange(360)-(phase+.5)/4)
    clean = a.s.ranges(surface+radius, 0., radius, np.cos(angle), np.sin(angle))
    rng = np.random.default_rng([22026, c["diameter_mm"], round(100*speed),
                                 c["nearest_cm"], phase])
    noisy = np.maximum(.12, clean + rng.normal(size=clean.shape)*c["noise_cm"]/100)
    step = 20//hz
    x[ticks >= 0] = noisy[::step]
    truth = np.zeros(len(t), bool)
    truth[ticks >= 0] = surface[::step] < io.LIMIT
    return x, t, truth


def measure(mask, truth, hz):
    alarm = mask.any(axis=1)
    pos = np.flatnonzero(truth)
    fired = np.flatnonzero(truth & alarm)
    return (int(1000*(fired[0]-pos[0])//hz) if fired.size else "",
            int((~truth & alarm).sum()))


def evaluate(c):
    for history in GAPS:
        x, t, truth = scene(c, history)
        fixed, f = measure(a.detect(x,t,"motion_lif"), truth, c["hz"])
        mask = a.detect(x,t,"adaptive")
        adaptive, g = measure(mask, truth, c["hz"])
        unsupported = mask.any(axis=1) & ~(x < io.LIMIT).any(axis=1)
        yield dict(**c, history=history, frames=int(truth.sum()),
                   fixed_ms=fixed, adaptive_ms=adaptive, fixed_false=f, adaptive_false=g, unsupported_clear=int((unsupported & ~truth).sum()))


def outcome(before, after):
    if before == "":
        return "miss_both" if after == "" else "gained"
    if after == "":
        return "lost"
    return "later" if after > before else "earlier" if after < before else "same"


def summarize(rows):
    groups = {}
    blank = {tuple(r[k] for k in AXES): r["adaptive_ms"] for r in rows if r["history"] == "blank"}
    for r in rows:
        for axis in ("all", *AXES[:-1]):
            groups.setdefault((r["history"], axis, r.get(axis,"all")), []).append(r)
    for (history, axis, value), group in groups.items():
        sampled = [r for r in group if r["frames"]]
        diffs = [r["adaptive_ms"]-r["fixed_ms"] for r in sampled
                 if r["fixed_ms"] != "" and r["adaptive_ms"] != ""]
        states = [outcome(r["fixed_ms"], r["adaptive_ms"]) for r in sampled]
        paired = [outcome(blank[tuple(r[k] for k in AXES)], r["adaptive_ms"]) for r in sampled]
        yield dict(history=history, axis=axis, value=value, cases=len(group),
                   sampled=len(sampled), fixed=sum(r["fixed_ms"] != "" for r in sampled),
                   adaptive=sum(r["adaptive_ms"] != "" for r in sampled),
                   lost=states.count("lost"), gained=states.count("gained"),
                   later=states.count("later"), earlier=states.count("earlier"),
                   max_extra_ms=max([0]+diffs), lost_vs_blank=paired.count("lost"),
                   gained_vs_blank=paired.count("gained"), later_vs_blank=paired.count("later"),
                   earlier_vs_blank=paired.count("earlier"),
                   unsupported_clear=sum(r["unsupported_clear"] for r in group))


def main():
    rows = []
    for i,c in enumerate(cases(),1):
        rows.extend(evaluate(c))
        if i % 72 == 0:
            print(i, "matched approaches", flush=True)
    summary = list(summarize(rows))
    io.save(HERE / "results/trials.csv", rows)
    io.save(HERE / "results/summary.csv", summary)
    for r in summary:
        if r["axis"] == "all":
            print("{history:8} fixed {fixed}/{sampled} adaptive {adaptive}/{sampled} | "
                  "lost {lost} gained {gained} later {later} max extra {max_extra_ms} ms | "
                  "vs blank lost {lost_vs_blank} later {later_vs_blank}".format(**r))


if __name__ == "__main__":
    main()
