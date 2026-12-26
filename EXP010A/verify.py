"""Recompute summary from local results and verify reference data."""
from collections import Counter
import generalize as g


def read(path):
    with path.open(newline="",encoding="utf-8-sig") as f:
        return list(g.csv.DictReader(f))


def verify():
    rows=read(g.HERE/"results/trials.csv")
    keys=("family","pair","mirror","noise_cm","seed","mode")
    expected=Counter(tuple(str(dict(c,mode=m)[k]) for k in keys)
                     for c,_ in g.cases() for m in g.MODES)
    if Counter(tuple(row[k] for k in keys) for row in rows)!=expected:
        raise ValueError("Case inventory mismatch")
    for r in rows:
        for key in ("noise_cm","active","inputs","motor","wide_frames"):
            r[key]=int(r[key])
        r["gap_cm"]=float(r["gap_cm"])
        r["flipped"]={"True":True,"False":False}[r["flipped"]]
        if r["inputs"]!=3*r["active"]+4*r["wide_frames"]:
            raise ValueError("Inconsistent input count")
    expected=[{k:str(v) for k,v in row.items()} for row in g.summary(rows)]
    for folder in ("results","reference"):
        if expected!=read(g.HERE/folder/"summary.csv"):
            raise ValueError("Summary mismatch in "+folder)
    if read(g.HERE/"reference/audit.csv")!=read(g.HERE/"results/audit.csv"):
        raise ValueError("Historical corridor replay mismatch")
    if read(g.HERE/"reference/stops.csv")!=read(g.HERE/"results/stops.csv"):
        raise ValueError("Stop replay mismatch")
    print(f"Verified {len(rows)} new trials, {len(expected)} summary rows and 5 historical pairs.")


if __name__=="__main__":
    verify()
