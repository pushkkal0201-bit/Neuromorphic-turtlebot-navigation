"""Offline, per-beam proximity detection. No ROS dependencies or commands."""
import argparse
import csv
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
METHODS = ("raw", "consecutive", "vote", "lif")
LIMIT, TAU, THRESHOLD = .20, .50, 1.60
SEED = 150026
SIDES = (("broad", 90), ("narrow", 269))


def validate(x, times):
    if x.ndim != 2 or len(x)==0 or x.shape[1]==0 or times.shape!=(len(x),):
        raise ValueError("Expected a nonempty time by ray array and matching timestamps")
    if not np.all(np.isfinite(times)) or not np.all((np.diff(times)>0)&(np.diff(times)<=.310001)):
        raise ValueError("Duplicate, reversed or discontinuous scan times")
    if not np.all(np.isposinf(x) | ((x>=.119999)&(x<=3.5))):
        raise ValueError("Invalid range")


def detect(x, times):
    """One independent neuron per ray. Reset state at every episode boundary."""
    x, times = np.asarray(x,float), np.asarray(times,float)
    validate(x,times)
    hit = x < LIMIT
    prior = np.zeros_like(hit)
    prior[1:] = hit[:-1]
    older = np.zeros_like(hit)
    older[2:] = hit[:-2]
    spike = np.zeros_like(hit)
    v = np.zeros(x.shape[1])
    for k, dt in enumerate(np.diff(times,prepend=times[0])):
        v *= np.exp(-dt/TAU)
        v += hit[k]
        spike[k] = v >= THRESHOLD
        v[spike[k]] = 0.
    vote = (hit & prior) | (hit & older) | (prior & older)
    return dict(raw=hit, consecutive=hit & prior, vote=vote, lif=spike)


def score(x, times, positive):
    """Aggregate beam events into first alarms, never treat silent reset frames as misses."""
    outputs = detect(x,times)
    for method, mask in outputs.items():
        idx = np.flatnonzero(mask.any(axis=1))
        yield dict(method=method, positive=int(positive), alarm=int(bool(idx.size)),
                   false_alarm=int(not positive and idx.size>0),
                   miss=int(positive and not idx.size),
                   latency_ms=round(1000*(times[idx[0]]-times[0]),3) if positive and idx.size else "",
                   input_hits=int(outputs["raw"].sum()), beam_events=int(mask.sum()))


def synthetic():
    """Matched, idealized side windows with independent or correlated range noise."""
    rng = np.random.default_rng(SEED)
    for rho in (0., .8):
        for sigma in (.01,.03):
            for label, _ in SIDES:
                angles = np.arange(-20,21)*6.28/359
                for distance in (.18,.23,.27):
                    truth = distance/np.cos(angles)
                    truth[np.abs(distance*np.tan(angles)) > (.08 if label=="broad" else .002)] = np.inf
                    for rep in range(30):
                        eps = rng.normal(size=(40,41))
                        for k in range(1,40):
                            eps[k] = rho*eps[k-1]+np.sqrt(1-rho*rho)*eps[k]
                        x = np.clip(truth + sigma*eps,.12,np.inf)
                        x[x>3.5] = np.inf
                        yield dict(target=label,nominal_m=distance,noise_cm=int(100*sigma),
                                   rho=rho,repeat=rep), x, np.arange(40)*.2


def read(path):
    with path.open(newline="",encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def recordings(folder):
    summary = read(folder/"summary.csv")
    refs = {(r["target"],float(r["nominal_m"])):r for r in summary}
    expected = {(name,d) for name,_ in SIDES for d in (.18,.23,.27)}
    if len(summary)!=6 or set(refs)!=expected:
        raise ValueError("Need one complete EXP014 sweep")
    for cm in (18,23,27):
        path = folder/f"scan_{cm}cm.csv"
        with path.open(newline="",encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            if next(reader,[]) != ["stamp_s"]+[f"ray_{i}" for i in range(360)]:
                raise ValueError(f"Wrong header in {path}")
            data = np.array(list(reader),float)
        if data.shape!=(40,361):
            raise ValueError(f"Expected 40 full scans in {path}")
        times = data[:,0]
        validate(data[:,1:],times)
        for label, i in SIDES:
            x = data[:,1+i-20:1+i+21]
            r = refs[label,cm/100]
            low = (x<LIMIT).sum(axis=1)
            center = x[:,20][x[:,20]<.35]
            checks = dict(scans=len(x),detected=(x<.35).any(axis=1).sum(),
                          center_hits=len(center),below_20cm=(low>0).sum(),isolated=(low==1).sum(),
                          median_rays=np.median((x<.35).sum(axis=1)))
            if len(center):
                checks["center_mean_m"] = round(float(center.mean()),5)
            if any(float(r[k])!=v for k,v in checks.items()):
                raise ValueError(f"Summary mismatch for {label} at {cm} cm")
            yield dict(target=label,nominal_m=cm/100), x, times


def evaluate(episodes):
    return [dict(**info,**r) for info,x,t in episodes for r in score(x,t,info["nominal_m"]<LIMIT)]


def summarize(rows):
    groups = {}
    for row in rows:
        key = (row.get("noise_cm",""),row.get("rho",""),row["target"],row["method"])
        groups.setdefault(key,[]).append(row)
    for (noise,rho,target,method),g in groups.items():
        delays = [r["latency_ms"] for r in g if r["latency_ms"]!=""]
        pos = sum(r["positive"] for r in g)
        yield dict(noise_cm=noise,rho=rho,target=target,method=method,positive=pos,
                   negative=len(g)-pos,false_alarms=sum(r["false_alarm"] for r in g),
                   missed=sum(r["miss"] for r in g),
                   median_ms=round(float(np.median(delays)),3) if delays else "",
                   beam_events=sum(r["beam_events"] for r in g))


def save(path, rows):
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def show(rows):
    for m in METHODS:
        g = [r for r in rows if r["method"]==m]
        pos = sum(r["positive"] for r in g)
        fp = sum(r["false_alarm"] for r in g)
        misses = sum(r["miss"] for r in g)
        delays = [r["latency_ms"] for r in g if r["latency_ms"]!=""]
        latency = f"{np.median(delays):.1f} ms" if delays else "n/a"
        print(f"{m:12} false alarms {fp}/{len(g)-pos} | misses {misses}/{pos} | median delay {latency} | beam events {sum(r['beam_events'] for r in g)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recording",type=Path)
    args = parser.parse_args()
    rows = evaluate(synthetic())
    out = HERE/"results"
    save(out/"synthetic.csv",rows)
    save(out/"summary.csv",list(summarize(rows)))
    print("Synthetic | 720 matched episodes")
    show(rows)
    if read(out/"summary.csv") != read(HERE/"reference/summary.csv"):
        raise ValueError("Synthetic reference mismatch")
    print("Verified 32 synthetic summary rows")
    if args.recording:
        real = evaluate(recordings(args.recording))
        path = out/args.recording.resolve().name/"gazebo.csv"
        save(path,real)
        print("Gazebo replay | 6 target windows from 3 recordings")
        show(real)
        print("Saved",path)


if __name__=="__main__":
    main()
