"""Matched offline trials on one course, no ROS."""
import csv
from pathlib import Path
import random
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'EXP028'))
from wake028 import Brain, save, CRUISE
from EXP002.robot import DT, ANGLES, ray, move, clearance

MODES = ('rule','baseline','gated')
LIMIT = 750


def rule(z):
    left,front,right = z
    if front<=.80:
        return (-.13,CRUISE) if left>=right else (CRUISE,-.13)
    if min(left,right)<=.68:
        return (CRUISE,-.13) if left<right else (-.13,CRUISE)
    return (CRUISE,CRUISE)


def outcome(pose,k):
    if clearance(pose)<=1e-10:
        return 'contact'
    if pose[0]>=2.9:
        return 'finish'
    if k>=LIMIT:
        return 'timeout'


def trial(mode,start,noise):
    if mode not in MODES:
        raise ValueError(mode)
    pose = start
    brain = Brain(mode=='gated')
    command = (CRUISE,CRUISE)
    inputs = motor = 0
    trace = []
    for k in range(LIMIT+1):
        end = outcome(pose,k)
        if end:
            return [mode,end,round(k*DT,2),inputs,motor],trace
        z = tuple(max(0,ray(pose,a)+noise[k][i]) for i,a in enumerate(ANGLES))
        if mode=='rule':
            pending = rule(z)
        else:
            pending,n,m = brain.step(z)
            inputs += n
            motor += m
        trace.append(pending)
        pose = move(pose,*command,DT)
        command = pending


def run():
    for cm in (0,3,8):
        for i in range(20):
            start = (.5,.42+.065*i,0.)
            rng = random.Random(29000+i)
            noise = [[rng.gauss(0,1)*cm/100 for _ in ANGLES] for _ in range(LIMIT)]
            results = [trial(mode,start,noise) for mode in MODES]
            a,b = results[1:]
            if a[1]!=b[1] or a[0][1:3]!=b[0][1:3] or a[0][-1]!=b[0][-1]:
                raise ValueError('Gate changed trajectory or spike count')
            for row,_ in results:
                yield [cm,i,*row]


def summarize(rows):
    if sorted(tuple(r[:3]) for r in rows)!=sorted((c,i,m) for c in (0,3,8) for i in range(20) for m in MODES):
        raise ValueError('Incomplete or duplicate trial')
    yield ['noise_cm','mode','runs','finish','contact','timeout','mean_finish_s','inputs','motor']
    for cm in ('all',0,3,8):
        for mode in MODES:
            part = [r for r in rows if r[2]==mode and cm in ('all',r[0])]
            finished = [r[4] for r in part if r[3]=='finish']
            yield [cm,mode,len(part),len(finished),sum(r[3]=='contact' for r in part),
                   sum(r[3]=='timeout' for r in part),round(mean(finished),4) if finished else '',
                   sum(r[5] for r in part),sum(r[6] for r in part)]


if __name__=='__main__':
    rows = list(run())
    (HERE/'results').mkdir(exist_ok=True)
    with (HERE/'results/trials.csv').open('w',newline='') as f:
        csv.writer(f).writerows([['noise_cm','start','mode','outcome','elapsed_s','inputs','motor'],*rows])
    save(HERE,list(summarize(rows)))
