"""Verify the paired design, recompute summaries and inspect terminal scans."""
import csv
import numpy as np
import paired as p


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def check(rows):
    items = list(p.cases())
    if len(rows) != 2*len(items):
        raise ValueError("Wrong trial count")
    typed = []
    for i, (case, boxes) in enumerate(items):
        a, b = rows[2*i:2*i+2]
        if a["identical"] != b["identical"]:
            raise ValueError("Command agreement mismatch")
        for r, mode in zip((a, b), p.MODES):
            if r["mode"] != mode or any(r[k] != str(v) for k,v in case.items()):
                raise ValueError("Unmatched case")
            if r["outcome"] not in p.nav.h.TERMINAL:
                raise ValueError("Unexpected outcome")
            if mode == "raw" and (int(r["inputs"]) or int(r["motor"])):
                raise ValueError("Raw baseline cannot fire")
            typed.append(dict(r, noise_cm=case["noise_cm"], inputs=int(r["inputs"]),
                              motor=int(r["motor"]), gap_cm=float(r["gap_cm"]),
                              path_m=float(r["path_m"]), identical=int(r["identical"])))
    return typed


def diagnose(rows):
    for case, boxes in p.cases():
        for r in rows:
            if r["outcome"] == "FINISH" or r["seed"] != str(case["seed"]):
                continue
            noise = np.random.default_rng(case["seed"]).normal(0, case["noise_cm"]/100, (127,360))
            last = []
            def sensor(k, xyz):
                msg = p.nav.h.b.scan(xyz, boxes, k, noise[k])
                last[:] = [k, xyz, msg]
                return msg
            result, _ = p.run(r["mode"], boxes, sensor)
            if any(r[k] != str(v) for k,v in result.items()):
                raise ValueError("Stop replay mismatch")
            k, xyz, msg = last
            clean = p.nav.h.b.scan(xyz, boxes, k, 0.)
            yield dict(seed=case["seed"], mode=r["mode"], outcome=r["outcome"],
                       gap_cm=r["gap_cm"], noisy_min_m=round(min(msg.ranges),5),
                       clean_min_m=round(min(clean.ranges),5),
                       front_m=round(p.nav.h.g.sectors(msg)[0][0],5),
                       clean_front_m=round(p.nav.h.g.sectors(clean)[0][0],5),
                       yaw_rad=round(xyz[2],5))


def main():
    folder = p.HERE/"results"
    rows = read(folder/"trials.csv")
    typed = check(rows)
    summary = [{k:str(v) for k,v in r.items()} for r in p.summarize(typed)]
    if summary != read(folder/"summary.csv"):
        raise ValueError("Summary mismatch")
    p.save(folder/"stops.csv", list(diagnose(rows)))
    for file in ("trials.csv","summary.csv","stops.csv"):
        if read(folder/file) != read(p.HERE/"reference"/file):
            raise ValueError("Reference mismatch in "+file)
    print(f"Verified {len(rows)} trials, {len(rows)//2} pairs and {len(summary)} summary rows.")
    print("Replayed all incomplete runs. See results/stops.csv")


if __name__ == "__main__":
    main()
