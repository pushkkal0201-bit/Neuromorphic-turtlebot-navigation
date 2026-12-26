"""Matched moving-beam replay. Offline only, no ROS commands."""
from pathlib import Path
import sys
from time import perf_counter_ns
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP018"))
import thin018 as b

METHODS = ("lif", "connected", "spatial_pair", "motion_lif", "motion_pair")


def pool(a, radius):
    """Centred circular maximum over the final (beam) axis."""
    if radius == 0:
        return a
    pad = np.concatenate((a[..., -radius:], a, a[..., :radius]), axis=-1)
    return np.lib.stride_tricks.sliding_window_view(pad, 2 * radius + 1, axis=-1).max(-1)


def detect(x, t, method):
    x, t = np.asarray(x, float), np.asarray(t, float)
    b.io.validate(x, t)
    if x.shape[1] != 360 or method not in METHODS or len(t) < 2:
        raise ValueError("Expected 360 beams, at least two scans and a known method")
    dt = t[1] - t[0]
    if not np.allclose(np.diff(t), dt, atol=1e-9, rtol=0):
        raise ValueError("Expected uniform timestamps")
    radius = int(round(60 * dt)) if method.startswith("motion") else 0
    hit = x < b.io.LIMIT
    if method != "lif":
        count = sum(np.roll(hit, j, axis=1).astype(np.int8) for j in range(-3, 4))
        if method.endswith("pair"):
            result = hit & (count >= 4)
            result[1:] |= hit[1:] & pool(hit[:-1], radius)
            return result
        drive = hit * (1.0 + .2 * (count - 1))
    else:
        drive = hit
    v = np.zeros(360)
    result = np.zeros_like(hit)
    for k in range(len(t)):
        if k:
            if radius:
                # Only transfer residual voltage from rays hit on the last scan.
                adjacent = pool(v * hit[k-1], radius)
                v = np.where(hit[k], np.maximum(v, adjacent), v)
            v *= np.exp(-(t[k] - t[k-1]) / b.io.TAU)
        v += drive[k]
        result[k] = v >= b.io.THRESHOLD
        v[result[k]] = 0
    return result


def evaluate(case):
    x, t, truth = b.scene(**case)
    pos = np.flatnonzero(truth)
    for method in METHODS:
        mask = detect(x, t, method)
        alarm = mask.any(axis=1)
        hits = np.flatnonzero(alarm & truth)
        delay = round(1000 * (t[hits[0]] - t[pos[0]])) if hits.size else ""
        yield dict(**case, method=method, frames=len(pos), hit=int(bool(hits.size)),
                   delay_ms=delay, clear=int((~truth).sum()), false=int((alarm & ~truth).sum()),
                   events=int(mask.sum()))


def timings():
    # Identical batches, rotating method order and discarding one warm-up round.
    batch = [b.scene("crossing", 4, hz, .15, 1, p)[:2]
             for hz in (5, 10, 20) for p in range(4)]
    scans = sum(len(t) for _, t in batch)
    samples = {name: [] for name in METHODS}
    for i in range(6):
        for name in METHODS[i:] + METHODS[:i]:
            start = perf_counter_ns()
            for x, t in batch:
                detect(x, t, name)
            elapsed = perf_counter_ns() - start
            if i:
                samples[name].append(elapsed / (1000 * scans))
    return [dict(method=k, median_us_per_scan=round(float(np.median(v)), 3))
            for k, v in samples.items()]


def main():
    rows = [r for c in b.cases() for r in evaluate(c)]
    summary = list(b.summarize(rows))
    for file, data in (("trials", rows), ("summary", summary), ("timings", timings())):
        b.io.save(HERE / f"results/{file}.csv", data)
    for r in summary:
        if r["axis"] == "all" or (r["axis"], r["value"]) == ("path_width", "crossing_4"):
            print("{value:11} {method:13} {detected}/{sampled} | false {false_frames}/{clear_frames}"
                  " | median {median_ms} ms | events {beam_events}".format(**r))
    print("Local batch timing (microseconds per scan)")
    for r in b.io.read(HERE / "results/timings.csv"):
        print(r["method"], r["median_us_per_scan"])


if __name__ == "__main__":
    main()
