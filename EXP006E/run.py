"""EXP-006E. Offline first-turn encoding study. No ROS or motion commands."""
import argparse
import csv
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
D = HERE.parent / "EXP006D"
sys.path.insert(0, str(D))
import benchmark as b
from controller import latency, Motor

MODES = ("raw", "fixed", "linear", "log", "reserved", "adaptive")
MAX = 3.5
FULL = MAX - b.RADIUS


def encode(values, mode):
    """Return ticks, decoded radial gaps and one shared calibration span."""
    if len(values) != 3 or not all(.12 <= v <= MAX for v in values):
        raise ValueError("Expected three capped sector ranges in [0.12, 3.5]")
    gaps = [max(0., v-b.RADIUS) for v in values]
    if mode == "raw":
        return (), gaps, FULL
    if mode == "fixed":
        ticks = tuple(map(latency, values))
        return ticks, [(t-10)/90 for t in ticks], 2.
    if mode not in MODES:
        raise ValueError(mode)
    reserve = mode in ("reserved", "adaptive")
    narrow = mode == "adaptive" and all(v == MAX or g <= 2 for v,g in zip(values,gaps))
    span = 2. if narrow else FULL
    bins = 179 if reserve else 180
    scale, inverse = (math.log1p, math.expm1) if mode == "log" else (float, float)
    ticks = tuple(190 if reserve and v == MAX else
                  10 + round(bins*scale(g)/scale(span)) for v,g in zip(values,gaps))
    decoded = [FULL if reserve and t == 190 else
               inverse((t-10)*scale(span)/bins) for t in ticks]
    return ticks, decoded, span


def decision(values, mode):
    # Restricted to EXP006D's ARM domain. No side synapses fire here.
    ticks, decoded, span = encode(values, mode)
    l,f,r = values
    if not (.54 <= f <= .76 and min(l,r) > 1):
        raise ValueError("Outside the initial turn envelope")
    if mode == "raw":
        return dict(turn=b.rule(values, mode), span_m=span, tied=l==r,
                    mae_cm=0., last_input_ms=None, motor_spikes=None)
    left, front, right = ticks
    brake = 0 if left >= right else 1
    spikes = [Motor().step([(front,16.)] if i==brake else []) for i in range(2)]
    if sum(map(len,spikes)) != 1:
        raise RuntimeError("Unexpected first-frame motor response")
    return dict(turn="LEFT" if spikes[0] else "RIGHT", span_m=span,
                tied=left==right, mae_cm=100*sum(abs(g-(v-b.RADIUS))
                for g,v in zip(decoded,values))/3, last_input_ms=max(ticks)/10,
                motor_spikes=sum(map(len,spikes)))


def paired(rows):
    """Reuse a matched trajectory only when the committed turn is identical."""
    cases = {}
    for row in rows:
        case = cases.setdefault(row["case"], {})
        if row["mode"] in case:
            raise ValueError("Duplicate case")
        case[row["mode"]] = row
    for name, case in cases.items():
        raw = case["raw"]
        fields = ("seed","box_x","box_y","left_m","front_m","right_m")
        if set(case) != set(b.MODES) or any(row[k]!=raw[k] for row in case.values() for k in fields):
            raise ValueError("Unpaired inputs")
        values = tuple(float(raw[k]) for k in fields[3:])
        for mode in MODES:
            d = decision(values,mode)
            if mode in ("raw","fixed") and d["turn"] != case["raw" if mode=="raw" else "snn"]["turn"]:
                raise ValueError("Baseline mismatch")
            matches = [row for row in case.values() if row["turn"]==d["turn"]]
            if len({(row["outcome"], row["min_gap_m"], row["seconds"]) for row in matches}) != 1:
                raise ValueError(f"{name}: missing or inconsistent trajectory")
            yield dict(case=name,layout=raw["layout"],mode=mode,**d,
                       differs_raw=d["turn"]!=raw["turn"],outcome=matches[0]["outcome"],
                       min_gap_m=matches[0]["min_gap_m"])


def mean(rows,key):
    return round(sum(r[key] for r in rows)/len(rows),5) if rows[0][key] is not None else None


def summary(rows):
    for layout in (*b.TYPES,"all"):
        for mode in MODES:
            g = [r for r in rows if r["mode"]==mode and layout in ("all",r["layout"])]
            yield dict(layout=layout,mode=mode,n=len(g),
                       finished=sum(r["outcome"]=="FINISH" for r in g),
                       contacts=sum(r["outcome"]=="CONTACT" for r in g),
                       differs_raw=sum(r["differs_raw"] for r in g),ties=sum(r["tied"] for r in g),
                       mae_cm=mean(g,"mae_cm"),last_input_ms=mean(g,"last_input_ms"),
                       motor_spikes=mean(g,"motor_spikes"))


def noise():
    # Matched synthetic sectors. Keep the capped right beam at max.
    rng = np.random.default_rng(606)
    truth = np.linspace(.15,3.49,3341)
    z = rng.normal(size=len(truth))
    for sigma in (0,2,5,10):
        readings = np.clip(truth+z*sigma/100,.12,MAX)
        for mode in MODES:
            decoded = np.array([encode((float(v),.65,MAX),mode)[1][0] for v in readings])
            error = abs(decoded-(truth-b.RADIUS))*100
            for label,mask in (("near",truth<=2.15),("far",truth>2.15)):
                yield dict(sigma_cm=sigma,mode=mode,band=label,n=int(mask.sum()),
                           mae_cm=round(float(error[mask].mean()),5))


def read(path):
    with path.open(newline="",encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def replay(rows):
    for row in rows:
        values = tuple(float(row[k]) for k in ("left_m","front_m","right_m"))
        turns = {m:decision(values,m)["turn"] for m in MODES}
        if turns["raw"]!=row["raw"] or turns["fixed"]!=row["ticks"]:
            raise ValueError("Recorded rule disagrees with replay")
        yield dict(stamp_ns=row["stamp_ns"],recorded_snn=row["snn"],**turns)


def save(name,rows):
    out = HERE/"results"
    out.mkdir(exist_ok=True)
    with (out/name).open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regenerate",action="store_true",help="rerun all 360 EXP006D trajectories")
    parser.add_argument("--replay",type=Path,nargs="+")
    args = parser.parse_args()
    cache = D/"results/trials.csv"
    cached = cache.exists() and not args.regenerate
    print("Using EXP006D results" if cached else "Regenerating EXP006D trajectories...",flush=True)
    trials = list(paired(read(cache) if cached else b.generate()))
    if len(trials)!=120*len(MODES):
        raise ValueError("Incomplete benchmark")
    table = list(summary(trials))
    save("trials.csv",trials)
    save("summary.csv",table)
    save("noise.csv",list(noise()))
    for row in table:
        if row["layout"]=="all":
            print("{mode:9} finish {finished:3}/120   contacts {contacts}   differs from raw {differs_raw}".format(**row))
    for path in args.replay or sorted((D/"results").glob("probe_*.csv")):
        rows = list(replay(read(path)))
        if not rows:
            raise ValueError(f"Empty probe {path}")
        save("replay_"+path.name,rows)
        print(path.name, "disagreements with raw over",len(rows),"scans")
        print({m:sum(r[m]!=r["raw"] for r in rows) for m in ("recorded_snn",*MODES[1:])})
