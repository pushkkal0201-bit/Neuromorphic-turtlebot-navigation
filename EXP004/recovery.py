"""EXP-004B. Paired close-range recovery trials. Run from EXP004."""
import csv
from math import radians, hypot
from pathlib import Path

from controller import Controller, CRUISE
from trial import STARTS, run
from EXP002.robot import ANGLES, DT, RADIUS, clearance, move, ray

HERE = Path(__file__).resolve().parent
ENTER, RELEASE = 0.10, 0.30
PIVOT = 0.13
STEPS = round(12 / DT)


class Recovery:
    """Override wheel commands while retaining the underlying SNN state."""

    def __init__(self):
        self.direction = 0

    def step(self, ranges, nominal):
        left, front, right = ranges
        gap = front - RADIUS
        if not self.direction and gap <= ENTER:
            self.direction = 1 if left >= right else -1
            return (0., 0.), "stop"
        if self.direction and gap < RELEASE:
            speed = PIVOT * self.direction
            return (-speed, speed), "pivot"
        self.direction = 0
        return nominal, "drive"


def simulate(start, guarded):
    neuron = Controller()
    guard = Recovery()
    pose = start
    wheels, state = (CRUISE, CRUISE), "drive"
    rows = []
    for k in range(STEPS + 1):
        gap = clearance(pose)  # Evaluation only
        rows.append(dict(t_s=k * DT, x=pose[0], y=pose[1], heading=pose[2],
                         clearance_m=gap, state=state, left_mps=wheels[0],
                         right_mps=wheels[1], contact=gap <= 1e-10))
        if gap <= 1e-10 or k == STEPS:
            break
        ranges = tuple(ray(pose, angle) for angle in ANGLES)
        nominal, _, _ = neuron.step(ranges)
        pending = guard.step(ranges, nominal) if guarded else (nominal, "drive")
        pose = move(pose, *wheels, DT)
        wheels, state = pending
    return rows


def metrics(rows):
    # The last sample has no subsequent motion interval.
    motion = rows[:-1]
    stops = [i for i, row in enumerate(motion) if row["state"] == "stop"]
    resume = None
    if stops:
        resume = next((i for i in range(stops[0]+1, len(motion))
                       if motion[i]["left_mps"] + motion[i]["right_mps"] > 0), None)
    path = sum(hypot(b["x"]-a["x"], b["y"]-a["y"]) for a, b in zip(rows, rows[1:]))
    return dict(contact=rows[-1]["contact"], seconds=rows[-1]["t_s"],
                min_gap_m=min(r["clearance_m"] for r in rows),
                path_m=path, stops=len(stops),
                first_resume_s="" if resume is None else (resume-stops[0])*DT,
                moving_clear=not rows[-1]["contact"] and path >= 0.50)


def cases():
    yield from STARTS.items()
    # The original close_start already covers 5 cm at zero heading.
    for cm in (3, 5, 8, 12, 20):
        for angle in (-30, -15, 0, 15, 30):
            if (cm, angle) != (5, 0):
                yield f"gap{cm}_yaw{angle}", (2.20-RADIUS-cm/100, 1., radians(angle))


def check_baseline(start, rows):
    original = run(start, "snn")
    fields = ("x", "y", "heading", "contact", "clearance_m")
    if len(rows) != len(original) or any(a[key] != b[key] for a, b in zip(
            rows, original) for key in fields):
        raise RuntimeError(f"Baseline mismatch at {start}")


def save(path, records):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def main():
    out = HERE / "results" / "recovery"
    out.mkdir(parents=True, exist_ok=True)
    records = []
    for name, pose in cases():
        for mode in ("snn", "guarded"):
            rows = simulate(pose, mode == "guarded")
            if mode == "snn":
                check_baseline(pose, rows)
            records.append(dict(start=name, mode=mode, **metrics(rows)))
            save(out / f"{name}_{mode}.csv", rows)
    save(out / "summary.csv", records)
    for mode in ("snn", "guarded"):
        group = [r for r in records if r["mode"] == mode]
        print(mode, len(group), "starts,", sum(r["contact"] for r in group),
              "contacts,", sum(r["moving_clear"] for r in group), "moving clear")


if __name__ == "__main__":
    main()
