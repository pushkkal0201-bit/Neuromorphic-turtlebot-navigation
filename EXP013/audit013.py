"""Read-only EXP012 stop audit. No commands or changes to the stop policy."""
import csv
from itertools import groupby
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP012"))
import noise012 as n

LIMIT = .20
SAMPLES = 100



def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def cluster(ranges):
    """Count low beams and the longest run, including the 359/0 seam."""
    x = np.asarray(ranges)
    if x.shape != (360,) or not np.all((x >= .12) & ((x <= 3.5) | np.isposinf(x))):
        raise ValueError("Invalid scan")
    mask = x < LIMIT
    count = int(mask.sum())
    if count in (0, 360):
        return count, count
    rotated = np.roll(mask, -int(np.argmin(mask)))
    return count, max(sum(1 for _ in g) for flag,g in groupby(rotated) if flag)


def longest_streak(low):
    """Longest consecutive hit sequence on any one beam."""
    streak = np.zeros(360, dtype=int)
    peak = 0
    for mask in low:
        streak = (streak + 1)*mask
        peak = max(peak, int(streak.max()))
    return peak


def resample(clean, sigma_cm, seed):
    """Independent counterfactual scans at the stopped pose, excluding trigger."""
    if sigma_cm < 0:
        raise ValueError("Invalid noise")
    rng = np.random.default_rng([130026, seed])
    noise = rng.normal(0, sigma_cm/100, (SAMPLES, 360))
    # Sensor clipping below .12 or above 3.5 cannot affect the .20 test.
    low = (np.asarray(clean) + noise) < LIMIT
    return int(low.any(axis=1).sum()), longest_streak(low)


def replay(item):
    case, boxes, ref = item
    seed = case["seed"]
    noise = np.random.default_rng(seed).normal(0, case["noise_cm"]/100, (127,360))
    history = {}

    def scan(k, pose):
        msg = n.h.b.scan(pose, boxes, k, noise[k])
        history[k] = pose, msg.ranges
        return msg

    result = n.run("hybrid", boxes, scan)
    for key, value in {**case, **result}.items():
        if str(value) != ref[key]:
            raise ValueError(f"EXP012 mismatch at {seed} in {key}")
    k = max(history)
    pose, ranges = history[k]
    count, longest = cluster(ranges)
    if any(min(v) < LIMIT for _,v in list(history.values())[:-1]):
        raise ValueError("Trial continued past a raw stop")
    clean = n.h.b.scan(pose, boxes, k, 0.).ranges
    gap = n.h.b.clearance(pose, boxes)
    close = result["outcome"] == "CLOSE_STOP"
    if close != bool(count or gap < .06):
        raise ValueError("Unexpected guard outcome")
    hits, sustained = resample(clean, case["noise_cm"], seed) if close else ("","")
    return dict(split=case["split"], seed=seed, noise_cm=case["noise_cm"],
                outcome=result["outcome"], time_s=round(k*n.h.b.DT,1),
                gap_cm=round(100*gap,4), measured_cm=round(100*min(ranges),4),
                clean_cm=round(100*min(clean),4), low_beams=count, longest_run=longest,
                clean_low=int(min(clean)<LIMIT), repeats_of_100=hits,
                max_same_beam_run=sustained)


def summarize(rows):
    for split in ("replay", "fresh"):
        for level in ("all", *n.LEVELS):
            group = [r for r in rows if r["split"]==split and level in ("all",r["noise_cm"])]
            if not group:
                continue
            stops = [r for r in group if r["outcome"]=="CLOSE_STOP"]
            yield dict(split=split, noise_cm=level, trials=len(group),
                       finished=sum(r["outcome"]=="FINISH" for r in group),
                       blocked=sum(r["outcome"]=="BLOCKED" for r in group),
                       close=len(stops), single=sum(r["low_beams"]==1 for r in stops),
                       adjacent=sum(r["longest_run"]>=2 for r in stops),
                       clean_low=sum(r["clean_low"] for r in stops),
                       gap_guard=sum(r["gap_cm"]<6 for r in stops),
                       repeat_hits=sum(r["repeats_of_100"] for r in stops),
                       repeat_scans=len(stops)*SAMPLES,
                       peak_streak=max((r["max_same_beam_run"] for r in stops),default=""))


def main(workers=1):
    from multiprocessing import Pool
    refs = [r for r in read(n.HERE/"reference/trials.csv") if r["mode"]=="hybrid"]
    cases = list(n.cases())
    if len(cases)!=len(refs) or len(refs)!=124:
        raise ValueError("Incomplete baseline")
    jobs = [(c,b,r) for (c,b),r in zip(cases,refs)]
    with Pool(workers) as pool:
        rows = []
        for i, row in enumerate(pool.imap(replay, jobs),1):
            rows.append(row)
            if i%20==0 or i==len(jobs):
                print(f"Reproduced {i}/{len(jobs)}",flush=True)
    folder = HERE/"results"
    folder.mkdir(exist_ok=True)
    summary = list(summarize(rows))
    n.prev.save(folder/"audit.csv",rows)
    n.prev.save(folder/"summary.csv",summary)
    for r in summary:
        if r["noise_cm"]=="all":
            print("{split} | {close} close stops | {single} single-beam | {adjacent} adjacent | {clean_low} clean below threshold | {repeat_hits}/{repeat_scans} redraws below threshold".format(**r))


if __name__=="__main__":
    main()
