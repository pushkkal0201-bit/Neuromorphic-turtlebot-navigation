"""Check every saved case by replay, then compare frozen baseline summaries."""
import repair023 as r
from verify018 import compare


def validate(rows):
    seen = set()
    for row in rows:
        key = (row["dataset"], row["case"], row["group"], row["method"])
        if key in seen:
            raise ValueError("Duplicate row")
        seen.add(key)
        if row["method"] != "adaptive" and row["unsupported_beams"]:
            raise ValueError("Unsupported output")
        if not 0 <= row["unsupported_clear"] <= row["false"] <= row["clear"]:
            raise ValueError("Invalid false alarm count")
        if len([d for d in row["delays"].split("|") if d != "-"]) > row["sampled"]:
            raise ValueError("Invalid target accounting")
    if len(seen) != 17280:
        raise ValueError("Incomplete grid")


def baselines(summary):
    out = {(x["group"], x["method"]): x for x in summary}
    for row in r.io.read(r.a.HERE/"reference/summary.csv"):
        if row["axis"] == "all" and row["method"] in ("motion_lif","adaptive"):
            method = "fixed" if row["method"] == "motion_lif" else "adaptive"
            for k in ("hits","sampled","events","false","clear"):
                if out["stress",method][k] != int(row[k]):
                    raise ValueError("EXP-021 mismatch: "+k)
    for row in r.io.read(r.h.HERE/"reference/summary.csv"):
        if row["axis"] != "all":
            continue
        group = row["history"]
        for method in ("fixed","adaptive"):
            if out[group,method]["hits"] != int(row[method]):
                raise ValueError("EXP-022 hits mismatch")
        for k in ("lost","gained","later","earlier","unsupported_clear"):
            if out[group,"adaptive"][k if k=="unsupported_clear" else k+"_fixed"] != int(row[k]):
                raise ValueError("EXP-022 mismatch: "+k)


def main():
    rows = list(r.trials())
    validate(rows)
    summary = list(r.summarize(rows))
    baselines(summary)
    compare(r.io.read(r.HERE/"results/trials.csv"), rows)
    for folder in ("results","reference"):
        compare(r.io.read(r.HERE/folder/"summary.csv"), summary)
    print(f"Verified {len(rows)} records, {len(summary)} summaries and EXP-021/022 baselines.")


if __name__ == "__main__":
    main()
