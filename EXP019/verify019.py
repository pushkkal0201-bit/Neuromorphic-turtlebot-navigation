"""Replay all cases, check saved rows and reproduce EXP-018 controls."""
import motion019 as m
from verify018 import compare


def validate(block):
    by = {r["method"]: r for r in block}
    if set(by) != set(m.METHODS) or len(by) != len(block):
        raise ValueError("Broken pairing")
    if len({tuple(r[k] for k in (*m.b.AXES, "frames", "clear")) for r in block}) != 1:
        raise ValueError("Mismatched case")
    for r in block:
        if (r["frames"] + r["clear"] != 4*r["hz"] + 1
                or not 0 <= r["false"] <= r["clear"]
                or r["hit"] > int(r["frames"] > 0)
                or r["hit"] != int(r["delay_ms"] != "")
                or r["events"] < r["false"] + r["hit"]):
            raise ValueError("Invalid scoring")
    for key in ("hit", "events", "false"):
        if by["motion_pair"][key] < by["spatial_pair"][key]:
            raise ValueError("Expanded pair window lost evidence")
    return by


def main():
    rows, pairs = [], []
    for c in m.b.cases():
        block = list(m.evaluate(c))
        pairs.append(validate(block))
        rows.extend(block)
    if len({tuple(r["lif"][a] for a in m.b.AXES) for r in pairs}) != 2592 or len(pairs) != 2592:
        raise ValueError("Invalid case grid")
    read = m.b.io.read
    compare(read(m.HERE / "results/trials.csv"), rows)
    summary = list(m.b.summarize(rows))
    for folder in ("results", "reference"):
        compare(read(m.HERE / folder / "summary.csv"), summary)
    def controls(data):
        return [r for r in data if r["method"] in m.METHODS[:3]]
    compare(controls(read(m.b.HERE / "reference/summary.csv")), controls(summary))
    for name in ("connected", "motion_pair"):
        delta = [p["motion_lif"]["hit"] - p[name]["hit"] for p in pairs]
        print("motion_lif vs", name, "gained", delta.count(1), "lost", delta.count(-1))
    print(f"Verified {len(rows)} records, {len(pairs)} cases, {len(summary)} summaries "
          f"and {len(controls(summary))} EXP-018 controls.")


if __name__ == "__main__":
    main()
