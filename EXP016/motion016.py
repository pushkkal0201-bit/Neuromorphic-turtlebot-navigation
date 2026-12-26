"""Offline moving targets around a fixed, idealized scanner. No ROS interface."""
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"EXP015"))
import detect015 as d

KINDS = ("approach", "crossing", "recede", "intermittent", "multiple")
SPEEDS = (.15, .45, 1.20, 1.60)
NOISE = (0, 1, 3)
T = np.arange(41)*.2
A = np.arange(360)*np.pi/180
U, V = np.cos(A), np.sin(A)
R = .02
PHASES = 12


def cases():
    for i, kind in enumerate(KINDS):
        for j, speed in enumerate(SPEEDS):
            for phase in range(PHASES):
                for sigma in NOISE:
                    yield dict(kind=kind, speed=speed, phase=phase, noise_cm=sigma,
                               seed=160026 + 1000*i + 100*j + phase)


def rays(x, y):
    """Nearest forward ray-circle intersection. One row per scan."""
    along = x[:,None]*U + y[:,None]*V
    disc = R**2 - (x[:,None]*V - y[:,None]*U)**2
    near = along - np.sqrt(np.maximum(0.,disc))
    return np.where((disc>=0)&(near>0)&(near<=3.5), near, np.inf)


def paths(kind, speed, phase):
    if kind not in KINDS or speed not in SPEEDS or phase not in range(PHASES):
        raise ValueError("Unknown trajectory")
    # Equally spaced offsets within one 200 ms scan period.
    offset = ((phase+.5)/PHASES-.5)*.2
    t = T - 4. - offset
    if kind in ("approach","recede"):
        sign = -1 if kind=="approach" else 1
        x = np.clip(.22+sign*speed*t,.18,.60)
        yield x, np.zeros_like(t), [(0,len(T))]
    elif kind=="intermittent":
        # A pass and a return pass, separated by at least one clear frame.
        yield np.full_like(t,.19),speed*(np.abs(t)-1.6),[(0,20),(20,len(T))]
    else:
        yield np.full_like(t,.19),speed*t,[(0,len(T))]
        if kind=="multiple":
            yield np.full_like(t,-.19),-speed*(t-.2),[(0,len(T))]


def scene(case):
    clean = np.full((len(T),360),np.inf)
    tracks = []
    for x,y,windows in paths(case["kind"],case["speed"],case["phase"]):
        clean = np.minimum(clean,rays(x,y))
        # Ground truth comes from continuous geometry sampled at scan stamps,
        # independent of beam spacing, noise and detector output.
        truth = np.hypot(x,y)-R < d.LIMIT
        sector = U>1e-9 if x[0]>0 else U< -1e-9
        tracks.append((truth,sector,windows))
    eps = np.random.default_rng(case["seed"]).normal(size=clean.shape)
    noisy = np.maximum(.12, clean + case["noise_cm"]*.01*eps)
    noisy[noisy>3.5] = np.inf
    return noisy, tracks


def score(mask, tracks):
    rows = []
    for track,(truth,sector,windows) in enumerate(tracks):
        alarm = mask[:,sector].any(axis=1)
        for encounter,(start,end) in enumerate(windows):
            positive = np.flatnonzero(truth[start:end])+start
            hits = positive[alarm[positive]]
            negatives = ~truth[start:end]
            after = int(positive[-1]+1) if positive.size else end
            tail = alarm[after:end]
            # Consecutive active frames immediately following exit, including
            # any noise triggers. Do not assume the first silence is permanent.
            linger = int(np.cumprod(tail).sum())
            rows.append(dict(track=track, encounter=encounter, frames=len(positive),
                             hit=int(bool(hits.size)),
                             delay_ms=int(200*(hits[0]-positive[0])) if hits.size else "",
                             clear_frames=int(negatives.sum()),
                             false_frames=int((alarm[start:end]&negatives).sum()),
                             post_frames=len(tail), post_hits=int(tail.sum()),
                             linger_ms=200*linger if tail.size else "",
                             events=int(mask[start:end,sector].sum())))
    return rows


def evaluate(case):
    x, tracks = scene(case)
    for method,mask in d.detect(x,T).items():
        for row in score(mask,tracks):
            yield dict(**case,method=method,**row)


def summarize(rows):
    # Keep each breakdown separate. Each row contributes once to each axis.
    groups = {}
    for r in rows:
        for axis,value in (("all","all"),("kind",r["kind"]),("speed",r["speed"]),
                           ("noise_cm",r["noise_cm"]),("frames",min(3,r["frames"]))):
            groups.setdefault((axis,value,r["method"]),[]).append(r)
    for (axis,value,method),group in groups.items():
        def total(key):
            return sum(r[key] for r in group)
        delays = [r["delay_ms"] for r in group if r["hit"]]
        linger = [r["linger_ms"] for r in group if r["post_frames"]]
        sampled = sum(r["frames"]>0 for r in group)
        yield dict(axis=axis,value=value,method=method,encounters=len(group),
                   between_scans=len(group)-sampled,sampled=sampled,detected=total("hit"),
                   missed_sampled=sampled-total("hit"),
                   median_ms=int(np.median(delays)) if delays else "",
                   clear_frames=total("clear_frames"),false_frames=total("false_frames"),
                   exits=len(linger),active_after_exit=sum(v>0 for v in linger),
                   longest_tail_ms=max(linger,default=""),events=total("events"))


def main():
    rows = [r for case in cases() for r in evaluate(case)]
    summary = list(summarize(rows))
    d.save(HERE/"results/encounters.csv",rows)
    d.save(HERE/"results/summary.csv",summary)
    for r in summary:
        if r["axis"]=="all":
            print("{method:12} detected {detected}/{sampled} sampled | missed {missed_sampled} | false frames {false_frames}/{clear_frames} | median {median_ms} ms | active after exit {active_after_exit}/{exits} | events {events}".format(**r))
    print("Between-scan encounters per method:",summary[0]["between_scans"])


if __name__=="__main__":
    main()
