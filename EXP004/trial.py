"""Range feedback with one full sensor frame of actuation delay."""
from math import pi, hypot
from controller import Controller, CRUISE
from EXP002.robot import DT, START, ANGLES, ray, clearance, move

STARTS = {
    'approach': START,
    'offset_left': (.5,1.35,0.),
    'offset_right': (.5,.65,0.),
    'wall': (2.,2.,pi/2),
    'corner': (1.,1.,-3*pi/4),
    'close_start': (2.,1.,0.),
}


def run(start, mode="snn", duration=12):
    controller = Controller()
    assert mode in ("straight","rule","snn")
    pose = start
    command = (CRUISE,CRUISE)
    rows = []
    for k in range(round(duration/DT)+1):
        ranges = tuple(ray(pose,a) for a in ANGLES)
        gap = clearance(pose)  # Evaluation only. Never passed to the controller.
        stop = gap <= 1e-10 or k==round(duration/DT)
        pending = command
        tokens, spikes = ('','',''), ([],[])
        if not stop and mode=="rule":
            left,front,right = ranges
            if front <= .80:
                pending = (-.13,CRUISE) if left >= right else (CRUISE,-.13)
            elif min(left,right) <= .68:
                pending = (CRUISE,-.13) if left < right else (-.13,CRUISE)
            else:
                pending = (CRUISE,CRUISE)
        if not stop and mode=="snn":
            pending,tokens,spikes = controller.step(ranges)
        if stop:
            command = (0.,0.)
        rows.append(dict(t_s=k*DT,x=pose[0],y=pose[1],heading=pose[2],
                         left_m=ranges[0],front_m=ranges[1],right_m=ranges[2],
                         left_tick=tokens[0],front_tick=tokens[1],right_tick=tokens[2],
                         left_spikes=len(spikes[0]),right_spikes=len(spikes[1]),
                         left_mps=command[0],right_mps=command[1],
                         clearance_m=gap,contact=gap<=1e-10))
        if stop:
            break
        pose = move(pose,*command,DT)
        command = pending
    return rows


def summary(name,mode,rows):
    return dict(start=name,mode=mode,
                contact=rows[-1]['contact'],seconds=rows[-1]['t_s'],
                min_gap_m=round(min(r['clearance_m'] for r in rows),5),
                path_m=round(sum(hypot(b['x']-a['x'],b['y']-a['y'])
                                 for a,b in zip(rows,rows[1:])),4),
                motor_spikes=sum(r['left_spikes']+r['right_spikes'] for r in rows))


if __name__ == '__main__':
    for name, pose in STARTS.items():
        for mode in ('straight','rule','snn'):
            print(summary(name,mode,run(pose,mode)))
