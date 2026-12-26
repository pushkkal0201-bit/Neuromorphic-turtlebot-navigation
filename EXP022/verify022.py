"""Replay, check pair integrity, and compare saved CSVs."""
import numpy as np
import history022 as h
from verify018 import compare


def validate(block):
    if tuple(r["history"] for r in block) != h.GAPS:
        raise ValueError("Missing or repeated history")
    keys = (*h.AXES, "frames", "fixed_ms", "fixed_false")
    if len({tuple(r[k] for k in keys) for r in block}) != 1:
        raise ValueError("Fixed response or approach changed")
    for r in block:
        for key in ("fixed_ms", "adaptive_ms"):
            ms = r[key]
            if ms != "" and (ms < 0 or ms*r["hz"] % 1000 or ms*r["hz"] >= 1000*r["frames"]):
                raise ValueError("Delay outside sampled encounter")
        if not 0 <= r["unsupported_clear"] <= r["adaptive_false"]:
            raise ValueError("Invalid unsupported alarm count")
        if not r["noise_cm"] and (r["fixed_false"] or r["adaptive_false"] != r["unsupported_clear"]):
            raise ValueError("Clean false alarm")


def main():
    rows, seen = [], set()
    for c in h.cases():
        seen.add(tuple(c.values()))
        block = list(h.evaluate(c))
        validate(block)
        x,t,truth = h.scene(c,"blank")
        for gap in h.GAPS[1:]:
            y,u,target = h.scene(c,gap)
            if not (np.array_equal(t,u) and np.array_equal(target,truth)
                    and np.array_equal(x[t>=0],y[u>=0]) and np.all(y[u<0] >= h.io.LIMIT)):
                raise ValueError("Invalid counterfactual")
        rows.extend(block)
    if len(seen) != 432 or len(rows) != 1728:
        raise ValueError("Grid mismatch")
    summary = list(h.summarize(rows))
    for r in summary:
        if r["adaptive"] != r["fixed"] + r["gained"] - r["lost"]:
            raise ValueError("Unbalanced hit counts")
    compare(h.io.read(h.HERE/"results/trials.csv"),rows)
    for folder in ("results","reference"):
        compare(h.io.read(h.HERE/folder/"summary.csv"),summary)
    print(f"Verified {len(seen)} matched approaches, {len(rows)} histories and {len(summary)} summaries.")


if __name__ == "__main__":
    main()
