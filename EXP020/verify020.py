"""Deterministic replay plus pairing and boundary checks."""
import stress020 as s
from verify018 import compare


def validate(block):
    if len(block) != len(s.m.METHODS) or {r["method"] for r in block} != set(s.m.METHODS):
        raise ValueError("Incomplete or duplicated method")
    keys = (*s.AXES, "targets", "sampled", "visible", "clear")
    if len({tuple(r[k] for k in keys) for r in block}) != 1:
        raise ValueError("Unmatched cases")
    for r in block:
        delays = [int(x) for x in r["delays"].split("|") if x]
        if not (0 <= r["hits"] <= r["visible"] <= r["sampled"] <= r["targets"]
                and len(delays) == r["hits"]
                and all(0 <= d <= 4000 and d*r["hz"] % 1000 == 0 for d in delays)
                and 0 <= r["false"] <= r["clear"] <= 4*r["hz"]+1
                and r["events"] >= r["hits"] + r["false"]):
            raise ValueError("Inconsistent scoring")
        if r["condition"] in ("clean", "drop") and r["false"]:
            raise ValueError("Unexpected clean alarm")


def main():
    rows = []
    seen = set()
    for c in s.cases():
        block = list(s.evaluate(c))
        validate(block)
        seen.add(tuple(c.values()))
        rows.extend(block)
    if len(seen) != 1728 or len(rows) != 8640:
        raise ValueError("Design changed")
    compare(s.io.read(s.HERE / "results/trials.csv"), rows)
    summary = list(s.summarize(rows))
    for folder in ("results", "reference"):
        compare(s.io.read(s.HERE / folder / "summary.csv"), summary)
    for r in summary:
        if r["axis"] == "all" and (r["targets"], r["sampled"], r["clear"]) != (2880, 2808, 47608):
            raise ValueError("Unexpected denominators")
    print(f"Verified {len(rows)} detector records, {len(seen)} episodes and {len(summary)} summaries.")


if __name__ == "__main__":
    main()
