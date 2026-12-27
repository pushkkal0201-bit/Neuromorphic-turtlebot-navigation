"""Offline audit of a saved EXP030 command trace."""
import csv
import json
from pathlib import Path
import sys
from continuous030 import Controller, DT, twist


def verify(folder):
    summary=json.loads((folder/'summary.json').read_text())
    with (folder/'trajectory.csv').open() as f:
        rows=list(csv.DictReader(f))
    if not rows:
        raise ValueError('Empty trace')
    brain=Controller()
    commands=motor=0
    for i,r in enumerate(rows):
        wheels,ticks,spikes=brain.step(tuple(float(r[k]) for k in ('left','front','right')))
        observed=tuple(float(r[k]) for k in ('t','vl','vr','left_tick','front_tick','right_tick',
                                             'left_spikes','right_spikes','v','w'))
        expected=(round(i*DT,6),*wheels,*ticks,*map(len,spikes),*twist(wheels))
        if observed!=expected or r['sent'] not in ('True','False'):
            raise ValueError(f'Controller mismatch at tick {i}')
        commands+=r['sent']=='True'
        motor+=sum(map(len,spikes))
    for k,v in dict(ticks=len(rows),commands=commands,motor_spikes=motor,input_events=len(rows)*3).items():
        if summary[k]!=v:
            raise ValueError('Count mismatch on '+k)
    print(f"Verified {len(rows)} neural frames and {commands} logged sends. Trial outcome {summary['status']}")


if __name__=='__main__':
    verify(Path(sys.argv[1]))
