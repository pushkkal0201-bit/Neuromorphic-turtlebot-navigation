"""Offline moving disks, paired across detectors. No motion commands."""
from pathlib import Path
from itertools import product
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP017"))
import spatial017 as s

io = s.m.d
METHODS = (*s.METHODS, "consecutive", "spatial_pair")
AXES = ("path", "diameter_mm", "hz", "speed", "noise_cm", "phase")


def cases():
    for values in product(("radial", "crossing"), (4, 10, 20, 40),
                          (5, 10, 20), (.02, .15, .6), (0, 1, 3), range(12)):
        yield dict(zip(AXES, values))


def scene(path, diameter_mm, hz, speed, noise_cm, phase):
    """Match physical path and noise at shared timestamps using a 20 Hz grid."""
    if (path not in ("radial", "crossing") or hz not in (5, 10, 20)
            or diameter_mm <= 0 or speed <= 0 or noise_cm < 0 or phase not in range(12)):
        raise ValueError("Invalid scene")
    t = np.arange(81) / 20
    radius = diameter_mm / 2000
    dt = t - 2 - ((phase + .5) / 12 - .5) * .2
    # Hold the closest surface at 18 cm across all diameters.
    if path == "radial":
        x, y = .18 + radius + speed * abs(dt), np.zeros_like(t)
    else:
        x, y = np.full_like(t, .18 + radius), speed * dt
    angle = np.deg2rad(((phase * 5) % 12 + .5) / 12)
    u, v = np.cos(s.m.A - angle), np.sin(s.m.A - angle)
    along = x[:, None] * u + y[:, None] * v
    disc = radius**2 - (x[:, None] * v - y[:, None] * u)**2
    near = along - np.sqrt(np.maximum(0, disc))
    clean = np.where((disc >= 0) & (near > 0) & (near <= 3.5), near, np.inf)
    rng = np.random.default_rng([18026, int(path == "crossing"), diameter_mm,
                                 round(speed * 1000), phase])
    noisy = np.maximum(.12, clean + rng.normal(size=clean.shape) * (noise_cm / 100))
    noisy[noisy > 3.5] = np.inf
    truth = np.hypot(x, y) - radius < io.LIMIT
    step = 20 // hz
    return noisy[::step], t[::step], truth[::step]


def detect(x, t):
    masks = s.detect(x, t)
    raw = masks["raw"]
    pair = np.zeros_like(raw)
    pair[1:] = raw[1:] & raw[:-1]
    return dict(**masks, consecutive=pair, spatial_pair=masks["spatial"] | pair)


def evaluate(case):
    x, t, truth = scene(**case)
    positives = np.flatnonzero(truth)
    for method, mask in detect(x, t).items():
        alarm = mask.any(axis=1)
        hits = np.flatnonzero(truth & alarm)
        delay = round(1000 * (t[hits[0]] - t[positives[0]])) if hits.size else ""
        yield dict(**case, method=method, frames=int(truth.sum()), hit=int(bool(hits.size)),
                   delay_ms=delay, clear=int((~truth).sum()), false=int((alarm & ~truth).sum()),
                   events=int(mask.sum()))


def summarize(rows):
    groups = {}
    for r in rows:
        for axis in ("all", *AXES[:-1], "path_width", "width_hz"):
            if axis == "path_width":
                value = f"{r['path']}_{r['diameter_mm']}"
            elif axis == "width_hz":
                value = f"{r['diameter_mm']}_{r['hz']}"
            else:
                value = r.get(axis, "all")
            groups.setdefault((axis, value, r["method"]), []).append(r)
    for (axis, value, method), group in groups.items():
        def total(key):
            return sum(r[key] for r in group)
        delays = [r["delay_ms"] for r in group if r["hit"]]
        sampled = sum(r["frames"] > 0 for r in group)
        yield dict(axis=axis, value=value, method=method, episodes=len(group),
                   sampled=sampled, detected=len(delays), between=len(group)-sampled,
                   median_ms=float(np.median(delays)) if delays else "",
                   false_frames=total("false"), clear_frames=total("clear"),
                   false_pct=round(100 * total("false") / total("clear"), 4),
                   beam_events=total("events"))


def main():
    rows = [row for c in cases() for row in evaluate(c)]
    summary = list(summarize(rows))
    io.save(HERE / "results/trials.csv", rows)
    io.save(HERE / "results/summary.csv", summary)
    for r in summary:
        if r["axis"] == "all":
            print("{method:13} {detected}/{sampled} | false {false_pct}% | "
                  "median {median_ms} ms | beam events {beam_events}".format(**r))
    print("Between scans per method:", summary[0]["between"])


if __name__ == "__main__":
    main()
