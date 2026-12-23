"""Generate a self-contained comparison replay, metrics and raw trial logs."""
import csv
import json
from pathlib import Path
from trial import STARTS, run, summary
from EXP002.robot import W,H,DT,RADIUS,OBSTACLES,ANGLES

HERE = Path(__file__).resolve().parent
MODES = ('straight','rule','snn')


def write_csv(path,rows):
    with path.open('w', newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    out=HERE/'results'
    out.mkdir(exist_ok=True)
    data={}
    metrics=[]
    fields='x y heading left_m front_m right_m left_mps right_mps clearance_m left_spikes right_spikes contact'.split()
    for name,start in STARTS.items():
        data[name]=[]
        for mode in MODES:
            rows=run(start,mode)
            write_csv(out/f'{name}_{mode}.csv',rows)
            metrics.append(summary(name,mode,rows))
            data[name].append([[round(r[k],6) for k in fields] for r in rows])
    write_csv(out/'summary.csv',metrics)
    config=dict(width=W,height=H,dt=DT,radius=RADIUS,obstacles=OBSTACLES,angles=ANGLES)
    template=(HERE/'replay.html.in').read_text(encoding='utf-8')
    replay=template.replace('/*DATA*/null',json.dumps([config,data],separators=(',',':')))
    (out/'index.html').write_text(replay,encoding='utf-8')
    for mode in MODES:
        trials=[m for m in metrics if m['mode']==mode]
        failures=[m['start'] for m in trials if m['contact']]
        print(f"{mode:10} {len(trials)-len(failures)}/{len(trials)} without contact | contact: {', '.join(failures) or 'none'}")
    print('Open results/index.html to replay the trials.')


if __name__=='__main__':
    main()
