"""Deterministic replay and matched target accounting."""
import adaptive021 as a
from verify018 import compare


def ids(r):
    return set(map(int, r["hit_ids"].split("|"))) if r["hit_ids"] else set()


def validate(block):
    by = {r["method"]: r for r in block}
    if len(block) != len(a.METHODS) or set(by) != set(a.METHODS):
        raise ValueError("Incomplete methods")
    keys = (*a.s.AXES, "targets", "sampled", "visible", "clear")
    if len({tuple(r[k] for k in keys) for r in block}) != 1:
        raise ValueError("Pair mismatch")
    for r in block:
        if not (ids(r) <= set(range(r["targets"])) and
                len(ids(r)) == r["hits"] <= r["visible"] <= r["sampled"] <= r["targets"]
                and 0 <= r["false"] <= r["clear"] <= 4*r["hz"]+1
                and len([v for v in r["delays"].split("|") if v]) == r["hits"]
                and r["events"] >= r["hits"] + r["false"]):
            raise ValueError("Invalid score")
        if r["condition"] in ("clean", "drop") and r["false"]:
            raise ValueError("Unexpected false frame")
    return by


def main():
    rows, seen = [], set()
    gain = loss = 0
    for c in a.cases():
        if c["seed"] not in range(24,48):
            raise ValueError("Unexpected seed")
        seen.add(tuple(c.values()))
        block = list(a.evaluate(c))
        pair = validate(block)
        fixed, adaptive = ids(pair["motion_lif"]), ids(pair["adaptive"])
        gain += len(adaptive-fixed)
        loss += len(fixed-adaptive)
        rows.extend(block)
    if len(seen) != 1728 or len(rows) != 6912:
        raise ValueError("Grid mismatch")
    read = a.s.io.read
    compare(read(a.HERE/"results/trials.csv"), rows)
    summary, targets = list(a.s.summarize(rows)), a.strata(rows)
    for folder in ("results", "reference"):
        compare(read(a.HERE/folder/"summary.csv"), summary)
        compare(read(a.HERE/folder/"targets.csv"), targets)
    for r in summary:
        if r["axis"] == "all":
            for axis in ("mm", "m_s"):
                for key in ("sampled", "hits"):
                    total = sum(t[key] for t in targets if t["axis"] == axis and t["method"] == r["method"])
                    if total != r[key]:
                        raise ValueError("Target totals mismatch")
    print("Adaptive vs motion_lif gained", gain, "lost", loss)
    print(f"Verified {len(rows)} records, {len(seen)} episodes, {len(summary)} summaries "
          f"and {len(targets)} target groups.")


if __name__ == "__main__":
    main()
