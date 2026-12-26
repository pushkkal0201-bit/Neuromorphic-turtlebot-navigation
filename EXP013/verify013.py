"""Validate cohorts, original terminal states, redraw counts and reference data."""
import audit013 as a


def validate(rows):
    refs = [r for r in a.read(a.n.HERE/"reference/trials.csv") if r["mode"]=="hybrid"]
    if len(rows)!=124 or len({r["seed"] for r in rows})!=124 or len(refs)!=124:
        raise ValueError("Incomplete or duplicate audit")
    for r, ref in zip(rows,refs):
        if any(r[k]!=ref[k] for k in ("seed","noise_cm","split","outcome")):
            raise ValueError("Unmatched trial")
        if r["outcome"]=="CLOSE_STOP":
            hits = int(r["repeats_of_100"])
            if not 0<=int(r["max_same_beam_run"])<=hits<=a.SAMPLES:
                raise ValueError("Invalid redraw counts")
        elif r["repeats_of_100"] or r["max_same_beam_run"]:
            raise ValueError("Redraws outside stop cohort")


def main():
    folder = a.HERE/"results"
    rows = a.read(folder/"audit.csv")
    validate(rows)
    for file in ("audit.csv","summary.csv"):
        if a.read(folder/file)!=a.read(a.HERE/"reference"/file):
            raise ValueError("Reference mismatch in "+file)
    stops = [r for r in rows if r["outcome"]=="CLOSE_STOP"]
    print(f"Verified {len(rows)} baseline runs, {len(stops)} stops and {len(stops)*a.SAMPLES} frozen-pose redraws.")


if __name__=="__main__":
    main()
