"""Paired offline ablation of the spiking components of EXP009."""
import csv
import sys
from functools import lru_cache
from pathlib import Path
from statistics import mean
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "EXP010A"))
import generalize as design
import navigation as nav

FAMILIES = ("staggered", "funnel", "corridor")
MODES = ("raw", "hybrid")
SEED = 110026


def cases():
    rng = np.random.default_rng(SEED)
    for family in FAMILIES:
        for layout in range(4):
            base = design.geometry(family, rng)
            for mirror in (1, -1):
                boxes = tuple((x, mirror*y) for x, y in base)
                for sigma, repeats in ((0, 1), (1, 2), (3, 2)):
                    for repeat in range(repeats):
                        yield dict(family=family, layout=layout, mirror=mirror,
                                   noise_cm=sigma, repeat=repeat,
                                   seed=int(rng.integers(2**31))), boxes


def raw_choose(values):
    left, right = min(values[1::2]), min(values[2::2])
    return dict(turn="LEFT" if left >= right else "RIGHT", motor_spikes=0)


def raw_correction(values):
    # These are binary threshold flags consumed by the same steering formula.
    left, right = min(values[1::2]), min(values[2::2])
    return None, None, [int(right <= .50), int(left <= .50)]


def run(mode, boxes, scan):
    if mode == "raw":
        # Scoped, serial substitutions keep the entire geometric planner,
        # dynamics, stop conditions and noise schedule identical.
        with patch.object(nav.h, "choose", raw_choose), patch.object(
                nav.h, "correction", raw_correction):
            result, commands = nav.simulate("dynamic", boxes, scan)
    elif mode == "hybrid":
        result, commands = nav.simulate("dynamic", boxes, scan)
    else:
        raise ValueError(mode)
    row = dict(mode=mode, outcome=result["outcome"], turn=result["initial"],
               flipped=int(result["flipped"]), gap_cm=result["gap_cm"],
               seconds=result["seconds"],
               path_m=round(sum(abs(v)*nav.h.b.DT for v, _ in commands), 6),
               inputs=result["inputs"] if mode == "hybrid" else 0,
               motor=result["motor"] if mode == "hybrid" else 0)
    return row, commands


def evaluate(item):
    case, boxes = item
    noise = np.random.default_rng(case["seed"]).normal(0, case["noise_cm"]/100, (127, 360))

    @lru_cache(None)
    def sensor(k, pose):
        return nav.h.b.scan(pose, boxes, k, noise[k])

    a, ca = run("raw", boxes, sensor)
    b, cb = run("hybrid", boxes, sensor)
    return [dict(**case, **row, identical=int(ca == cb)) for row in (a, b)]


def summarize(rows):
    for family in ("all", *FAMILIES):
        for noise in ("all", 0, 1, 3):
            group = [r for r in rows if family in ("all", r["family"])
                     and noise in ("all", r["noise_cm"])]
            if not group or len(group)%2:
                raise ValueError("Incomplete group")
            for mode in MODES:
                sub = [r for r in group if r["mode"] == mode]
                finished = [r for r in sub if r["outcome"] == "FINISH"]
                yield dict(family=family, noise_cm=noise, mode=mode, trials=len(sub),
                           finished=len(finished), close_stops=sum(r["outcome"]=="CLOSE_STOP" for r in sub),
                           identical=sum(r["identical"] for r in sub),
                           mean_min_gap_cm=round(mean(r["gap_cm"] for r in sub), 4),
                           finish_path_m=round(mean(r["path_m"] for r in finished), 4) if finished else "",
                           inputs=sum(r["inputs"] for r in sub), motor=sum(r["motor"] for r in sub))


def save(file, rows):
    with file.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(workers=1):
    from multiprocessing import Pool
    items = list(cases())
    rows = []
    with Pool(workers) as pool:
        for i, pair in enumerate(pool.imap(evaluate, items), 1):
            rows.extend(pair)
            if i % 12 == 0:
                print(f"{i}/{len(items)} pairs", flush=True)
    folder = HERE / "results"
    folder.mkdir(exist_ok=True)
    summary = list(summarize(rows))
    save(folder/"trials.csv", rows)
    save(folder/"summary.csv", summary)
    for r in summary:
        if r["noise_cm"] == "all":
            print("{family:10} {mode:7} finish {finished}/{trials} | identical {identical} | mean minimum gap {mean_min_gap_cm} cm | inputs {inputs} | motor {motor}".format(**r))


if __name__ == "__main__":
    main()
