"""Check local trial coverage and compare aggregate counts with the published run."""
import csv
from collections import Counter
import robustness as r


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def verify():
    rows=read(r.HERE/"results/trials.csv")
    keys=("split","family","pair","mirror","noise_cm","seed","mode")
    expected=Counter(tuple(str(dict(case,mode=m)[k]) for k in keys)
                     for split in r.SPLITS for case,_ in r.cases(split) for m in r.MODES)
    if Counter(tuple(row[k] for k in keys) for row in rows)!=expected:
        raise ValueError("Missing, duplicated or unmatched trials")
    for row in rows:
        if row["mode"]=="wide_start" and row["same_commands"]!="True":
            raise ValueError("Wide-start trajectory mismatch")
        for field in ("noise_cm","inputs","active","motor"):
            row[field]=int(row[field])
        row["gap_cm"]=float(row["gap_cm"])
        for field in ("override","same_turn","same_commands","gained","lost"):
            row[field]={"True":True,"False":False}[row[field]]
    summary=[{k:str(v) for k,v in row.items()} for row in r.summarize(rows)]
    for path in ("results/summary.csv","reference/summary.csv"):
        if summary!=read(r.HERE/path):
            raise ValueError("Summary differs from "+path)
    print(f"Verified {len(rows)} trials and {len(summary)} summary rows.")


if __name__=="__main__":
    verify()
