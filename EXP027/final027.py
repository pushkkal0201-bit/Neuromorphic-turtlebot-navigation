"""Regenerate the paired trials and assemble an offline report."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean, median
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/f'EXP{x}') for x in ('011','026')]
import paired as p
import bench026 as bench


def read(exp, name='summary'):
    with (HERE.parent/exp/'reference'/f'{name}.csv').open() as f:
        return list(csv.DictReader(f))


def replay(item, refs):
    case, boxes = item
    noise = np.random.default_rng(case['seed']).normal(0,case['noise_cm']/100,(127,360))
    data = dict(**case, boxes=np.round(boxes,5).tolist())
    commands = []
    for mode in p.MODES:
        poses = {}

        def sensor(k,pose):
            poses[k] = pose
            return p.nav.h.b.scan(pose,boxes,k,noise[k])

        row, cmd = p.run(mode,boxes,sensor)
        commands.append(cmd)
        expected = refs[mode]
        for field,value in {**case,**row}.items():
            if str(value) != expected[field]:
                raise ValueError(f'{case} {mode} {field} differs from EXP011')
        if len(poses)!=round(row['seconds']/.2)+1:
            raise ValueError('Missing pose')
        data[mode] = dict(**row, path=np.round(list(poses.values()),5).tolist())
    data['identical'] = commands[0]==commands[1]
    if any(int(x['identical'])!=data['identical'] for x in refs.values()):
        raise ValueError('Command equality mismatch')
    return data


def stats(rows):
    def finish(m):
        return sum(x[m]['outcome']=='FINISH' for x in rows)
    delta = [x['hybrid']['gap_cm']-x['raw']['gap_cm'] for x in rows]
    return dict(pairs=len(rows),raw=finish('raw'),hybrid=finish('hybrid'),
                discordant=sum((x['raw']['outcome']=='FINISH') !=
                               (x['hybrid']['outcome']=='FINISH') for x in rows),
                identical=sum(x['identical'] for x in rows),
                mean_delta_cm=round(mean(delta),5),median_delta_cm=round(median(delta),5),
                inputs=sum(x['hybrid']['inputs'] for x in rows),
                motor=sum(x['hybrid']['motor'] for x in rows))


def groups(rows):
    yield dict(group='all',**stats(rows))
    for field,values in [('family',p.FAMILIES),('noise_cm',(0,1,3))]:
        for v in values:
            yield dict(group=f'{field}={v}',**stats([x for x in rows if x[field]==v]))


def detectors():
    stress = [x for x in read('EXP020') if x['axis']=='all']
    history = [x for x in read('EXP023') if x['group'] in ('stress','gap_0')
               and x['method'] in ('fixed','approach')]
    if len(stress)!=5 or len(history)!=4:
        raise ValueError('Incomplete detector summaries')
    for x in stress+history:
        for k,n in [('hits','sampled'),('false','clear')]:
            if not 0<=int(x[k])<=int(x[n]) or int(x[n])<=0:
                raise ValueError('Invalid counts')
    activity = read('EXP026')
    if [list(x.values()) for x in activity]!=[list(map(str,y)) for y in bench.summary()]:
        raise ValueError('Activity mismatch')
    return dict(stress=stress,history=history,activity=activity)


def main():
    refs = read('EXP011','trials')
    if len(refs)!=240:
        raise ValueError('Incomplete trial set')
    rows = []
    for i,item in enumerate(p.cases()):
        rows.append(replay(item,{x['mode']:x for x in refs[2*i:2*i+2]}))
        if len(rows)%20==0:
            print(len(rows),'pairs verified',flush=True)
    summary = list(groups(rows))
    out = HERE/'results'
    out.mkdir(exist_ok=True)
    with (out/'summary.csv').open('w',newline='') as f:
        w = csv.DictWriter(f,summary[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(summary)
    if (out/'summary.csv').read_text()!=(HERE/'reference/summary.csv').read_text():
        raise ValueError('Summary mismatch')
    payload = json.dumps(dict(rows=rows,summary=summary,**detectors()),separators=(',',':'),allow_nan=False)
    html = (HERE/'dashboard.in').read_text(encoding='utf8').replace('__DATA__',payload)
    (out/'EXP027.html').write_text(html,encoding='utf8')
    print(summary[0])
    print('Verified 240 navigation trials. Open',out/'EXP027.html')


if __name__=='__main__':
    main()
