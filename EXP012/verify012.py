"""Cross-check trial pairings, EXP011 replay and the published aggregates."""
import csv
import noise012 as n


def read(file):
    with file.open(newline="") as f:
        return list(csv.DictReader(f))


def check(rows):
    old = {r["seed"]:r for r in read(n.prev.HERE/"reference/trials.csv")
           if r["family"]=="corridor" and r["mode"]=="hybrid"}
    seen = set()
    items = list(n.cases())
    if len(rows) != len(items)*len(n.MODES):
        raise ValueError("Incomplete benchmark")
    typed = []
    for i, (case, _) in enumerate(items):
        for j, mode in enumerate(n.MODES):
            r = rows[i*len(n.MODES)+j]
            if r["mode"] != mode or any(r[k]!=str(v) for k,v in case.items()):
                raise ValueError("Incorrect pairing")
            if case["split"]=="replay" and mode=="hybrid":
                for key in ("outcome","gap_cm","path_m","inputs","motor"):
                    if r[key] != old[r["seed"]][key]:
                        raise ValueError("EXP011 replay mismatch in "+key)
                seen.add(r["seed"])
            data = dict(r, gap_cm=float(r["gap_cm"]),path_m=float(r["path_m"]))
            for key in ("inputs","motor","extra_inputs","extra_spikes","corrections","noise_cm"):
                data[key] = int(r[key])
                if data[key] < 0:
                    raise ValueError(key)
            if mode=="spike" and data["extra_spikes"]!=data["corrections"]:
                raise ValueError("Spike accounting error")
            typed.append(data)
    if seen != set(old):
        raise ValueError("Missing historical trial")
    return typed


def main():
    folder = n.HERE/"results"
    rows = read(folder/"trials.csv")
    summary = [{k:str(v) for k,v in r.items()} for r in n.summarize(check(rows))]
    if read(folder/"summary.csv") != summary:
        raise ValueError("Summary mismatch")
    for name in ("trials.csv","summary.csv"):
        if read(folder/name)!=read(n.HERE/"reference"/name):
            raise ValueError("Published reference mismatch in "+name)
    print(f"Verified {len(rows)} trials, {len(rows)//4} paired cases, {len(summary)} summary rows and 40 EXP011 baselines.")


if __name__=="__main__":
    main()
