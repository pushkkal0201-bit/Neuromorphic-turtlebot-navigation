"""Recompute summaries and compare clean ray overlap for the missed crossings."""
from collections import Counter
import motion016 as m
import numpy as np


def verify(rows):
    expected = Counter()
    cases = list(m.cases())
    for c in cases:
        for i,(_,_,windows) in enumerate(m.paths(c["kind"],c["speed"],c["phase"])):
            for j in range(len(windows)):
                for method in m.d.METHODS:
                    expected[(*c.values(),method,i,j)] += 1
    keys = (*cases[0],"method","track","encounter")
    if Counter(tuple(r[k] for k in keys) for r in rows)!=expected:
        raise ValueError("Missing, duplicate or unmatched rows")
    for r in rows:
        if not (0<=r["post_hits"]<=r["false_frames"]<=r["clear_frames"] and
                0<=r["hit"]<=min(1,r["frames"])):
            raise ValueError("Invalid counts")
        if bool(r["hit"]) != (r["delay_ms"]!=""):
            raise ValueError("Invalid delay")
    return list(m.summarize(rows))


def diagnose(rows):
    lookup = {(r["kind"],r["speed"],r["phase"],r["track"],r["encounter"]):r
              for r in rows if r["method"]=="lif" and r["noise_cm"]==0}
    detail = []
    for case in m.cases():
        if case["noise_cm"]:
            continue
        x, tracks = m.scene(case)
        for i,(truth,sector,windows) in enumerate(tracks):
            for j,(a,b) in enumerate(windows):
                r = lookup[case["kind"],case["speed"],case["phase"],i,j]
                if r["frames"]<2:
                    continue
                low = x[a:b,sector] < m.d.LIMIT
                shared = int((low[:-1]&low[1:]).any())
                detail.append(dict(kind=r["kind"],speed=r["speed"],phase=r["phase"],
                                   track=i,encounter=j,frames=r["frames"],
                                   shared_ray=shared,lif_hit=r["hit"]))
    return detail


def main():
    folder = m.HERE/"results"
    rows = m.d.read(folder/"encounters.csv")
    for r in rows:
        for k in r:
            if k not in ("kind","method") and r[k]!="":
                r[k] = float(r[k]) if k=="speed" else int(r[k])
    summary = [{k:str(v) for k,v in r.items()} for r in verify(rows)]
    if summary!=m.d.read(folder/"summary.csv") or summary!=m.d.read(m.HERE/"reference/summary.csv"):
        raise ValueError("Summary mismatch")
    detail = diagnose(rows)
    m.d.save(folder/"overlap.csv",detail)
    if m.d.read(folder/"overlap.csv")!=m.d.read(m.HERE/"reference/overlap.csv"):
        raise ValueError("Overlap mismatch")
    misses = [r for r in detail if not r["lif_hit"]]
    print(f"Clean multi-frame LIF misses without consecutive ray overlap: {sum(1-r['shared_ray'] for r in misses)}/{len(misses)}")
    print(f"Verified {len(rows)} encounter records, {len(summary)} summary rows and {len(detail)} clean overlap checks.")


if __name__=="__main__":
    main()
