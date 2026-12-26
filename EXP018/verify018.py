"""Replay all saved data and check accounting independently of detector logic."""
import thin018 as b


def compare(actual, expected):
    if len(actual) != len(expected):
        raise ValueError("Row count mismatch")
    for i, (a, e) in enumerate(zip(actual, expected), 1):
        if a != {k: str(v) for k, v in e.items()}:
            raise ValueError(f"Mismatch at row {i}")


def validate(block):
    rows = {r["method"]: r for r in block}
    if len(block) != len(b.METHODS) or set(rows) != set(b.METHODS):
        raise ValueError("Incomplete or duplicate pair")
    if len({tuple(r[k] for k in (*b.AXES, "frames", "clear")) for r in block}) != 1:
        raise ValueError("Unmatched scenes")
    for r in block:
        if (r["frames"] + r["clear"] != 4 * r["hz"] + 1
                or not 0 <= r["false"] <= r["clear"]
                or r["hit"] > int(r["frames"] > 0)
                or r["hit"] != int(r["delay_ms"] != "")):
            raise ValueError("Invalid accounting")
        for k in ("hit", "false", "events"):
            if r[k] > rows["raw"][k]:
                raise ValueError("Unsupported alarm")
    for union, temporal in (("combined", "lif"), ("spatial_pair", "consecutive")):
        if rows[union]["hit"] != max(rows["spatial"]["hit"], rows[temporal]["hit"]):
            raise ValueError("Wrong union")
    return rows


def main():
    cases = list(b.cases())
    if len(cases) != 2592 or len({tuple(c.values()) for c in cases}) != 2592:
        raise ValueError("Design changed")
    rows, pairs = [], []
    for case in cases:
        block = list(b.evaluate(case))
        pairs.append(validate(block))
        rows.extend(block)
    summary = list(b.summarize(rows))
    compare(b.io.read(b.HERE / "results/trials.csv"), rows)
    for folder in ("results", "reference"):
        compare(b.io.read(b.HERE / folder / "summary.csv"), summary)
    for label, group in (("all", pairs), ("4 mm", [p for p in pairs if p["raw"]["diameter_mm"] == 4])):
        diff = [p["connected"]["hit"] - p["spatial_pair"]["hit"] for p in group]
        extra = sum(p["connected"]["false"] - p["spatial_pair"]["false"] for p in group)
        print(label, "connected vs spatial_pair | gained", diff.count(1),
              "| lost", diff.count(-1), "| extra false frames", extra)
    print(f"Verified {len(rows)} records, {len(pairs)} cases and {len(summary)} summary rows.")


if __name__ == "__main__":
    main()
