"""Offline spatial support experiment using the EXP-016 simulator unchanged."""
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP016"))
import motion016 as m

METHODS = ("raw", "lif", "spatial", "connected", "combined")


def detect(x, times):
    """Full circle, 360 rays. All methods are causal and reset per episode."""
    base = m.d.detect(x, times)
    hit = base["raw"]
    if hit.shape[1] != 360:
        raise ValueError("Expected a full 360-ray scan")
    # A neighbour contributes only if the central beam also returned a hit.
    count = sum(np.roll(hit, j, axis=1).astype(np.int8) for j in range(-3, 4))
    spatial = hit & (count >= 4)
    spikes = np.zeros_like(hit)
    v = np.zeros(360)
    for k, dt in enumerate(np.diff(times, prepend=times[0])):
        v *= np.exp(-dt / m.d.TAU)
        v += hit[k] * (1.0 + 0.2 * (count[k] - 1))
        spikes[k] = v >= m.d.THRESHOLD
        v[spikes[k]] = 0
    return dict(raw=hit, lif=base["lif"], spatial=spatial, connected=spikes,
                combined=spatial | base["lif"])


def evaluate(case):
    x, tracks = m.scene(case)
    for method, mask in detect(x, m.T).items():
        for row in m.score(mask, tracks):
            yield dict(**case, method=method, **row)


def main():
    rows = [row for case in m.cases() for row in evaluate(case)]
    summary = list(m.summarize(rows))
    m.d.save(HERE / "results/encounters.csv", rows)
    m.d.save(HERE / "results/summary.csv", summary)
    for r in summary:
        if r["axis"] == "all":
            one = next(t for t in summary if t["axis"] == "frames"
                       and t["value"] == 1 and t["method"] == r["method"])
            print("{method:10} detected {detected}/{sampled} | false frames "
                  "{false_frames}/{clear_frames} | median {median_ms} ms".format(**r),
                  f"| single frame {one['detected']}/{one['sampled']}")
    print("Between scans per method:", summary[0]["between_scans"])


if __name__ == "__main__":
    main()
