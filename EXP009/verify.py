"""Check paired runs, event totals and local results against the published reference."""
import csv
from collections import Counter
import benchmark009 as b


def read(path):
    with path.open(newline="",encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def verify():
    rows=read(b.HERE/"results/trials.csv")
    keys=("split","family","pair","mirror","noise_cm","seed","mode")
    expected=Counter(tuple(str(dict(c,mode=m)[k]) for k in keys)
                     for split in b.SPLITS for c,_ in b.cases(split) for m in b.MODES)
    if Counter(tuple(row[k] for k in keys) for row in rows)!=expected:
        raise ValueError("Duplicate, missing or unmatched trials")
    groups={}
    for r in rows:
        for k in r:
            if k in ("noise_cm","inputs","active","motor","wide_frames","changes") or k.startswith(("gain_","loss_")):
                r[k]=int(r[k])
        r["gap_cm"]=float(r["gap_cm"])
        r["flipped"]={"True":True,"False":False}[r["flipped"]]
        if r["inputs"]!=3*r["active"]+4*r["wide_frames"]:
            raise ValueError("Inconsistent input count")
        groups.setdefault((r["seed"],r["noise_cm"]),{})[r["mode"]]=r
    for group in groups.values():
        for row in group.values():
            for ref in b.MODES[:-1]:
                delta=int(row["outcome"]=="FINISH")-int(group[ref]["outcome"]=="FINISH")
                if (row["gain_"+ref],row["loss_"+ref])!=(max(0,delta),max(0,-delta)):
                    raise ValueError("Invalid matched comparison")
    expected=[{k:str(v) for k,v in r.items()} for r in b.summarize(rows)]
    for path in ("results/summary.csv","reference/summary.csv"):
        if read(b.HERE/path)!=expected:
            raise ValueError("Mismatch against "+path)
    print(f"Verified {len(rows)} trials, {len(groups)} paired cases and {len(expected)} summary rows.")


if __name__=="__main__":
    verify()
