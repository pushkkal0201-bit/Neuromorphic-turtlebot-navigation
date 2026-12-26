"""Check saved encounters by deterministic replay and compare both references."""
import spatial017 as s


def check(actual, expected, label):
    if len(actual) != len(expected):
        raise ValueError(f"{label} count mismatch")
    for i, (a, b) in enumerate(zip(actual, expected), 1):
        if a != {k: str(v) for k, v in b.items()}:
            raise ValueError(f"{label} mismatch at row {i}")


def main():
    read = s.m.d.read
    rows = []
    for case in s.m.cases():
        block = list(s.evaluate(case))
        keys = [(r["track"], r["encounter"], r["method"]) for r in block]
        if len(set(keys)) != len(keys):
            raise ValueError("Duplicate encounter")
        groups = {}
        for r in block:
            groups.setdefault((r["track"], r["encounter"]), {})[r["method"]] = r
        for group in groups.values():
            if set(group) != set(s.METHODS) or len({r["frames"] for r in group.values()}) != 1:
                raise ValueError("Unpaired methods")
            if any(r["hit"] > group["raw"]["hit"] for r in group.values()):
                raise ValueError("Alarm without raw evidence")
        rows.extend(block)
    if len(rows) != 5040:
        raise ValueError("Unexpected design size")
    check(read(s.HERE / "results/encounters.csv"), rows, "encounter")
    summary = list(s.m.summarize(rows))
    check(read(s.HERE / "results/summary.csv"), summary, "summary")
    check(read(s.HERE / "reference/summary.csv"), summary, "reference")
    def baselines(data):
        return [r for r in data if r["method"] in ("raw", "lif")]
    check(baselines(read(s.m.HERE / "reference/summary.csv")), baselines(summary), "EXP-016")
    print(f"Verified {len(rows)} encounter records, {len(summary)} summary rows "
          f"and {len(baselines(summary))} EXP-016 baseline rows.")


if __name__ == "__main__":
    main()
