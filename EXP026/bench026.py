"""Offline per-scan timing and beam equivalence at 5 Hz."""
import argparse
import csv
from pathlib import Path
import sys
from time import perf_counter_ns
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'EXP025B'))
from stream025 import Stream, r


def cases():
    rng = np.random.default_rng(2601)
    for name, width, noise in [('clear',0,0), ('thin',1,0), ('panel',12,0), ('clutter',4,.04)]:
        x = np.full((96,360), np.inf)
        for i, row in enumerate(x):
            row[rng.random(360)<noise] = .19
            row[(340+5*i+np.arange(width))%360] = .17 if i%24 >= 6 else .23
        yield name, x


def single(method):
    """Fresh state per episode. Caller suppresses first output during priming."""
    if method == 'dual':
        return Stream().step
    if method == 'raw':
        return lambda z: z < r.io.LIMIT
    if method not in ('pair','approach'):
        raise ValueError(method)
    prev = np.full(360,np.inf)
    voltage = np.zeros(360)
    history = np.zeros(360)
    k = 0

    def step(z):
        nonlocal prev, voltage, history, k
        hit, last = z < r.io.LIMIT, prev < r.io.LIMIT
        count = r.neighbours(hit[None])[0]
        if method == 'pair':
            out = hit & ((count >= 4) | r.a.s.m.pool(last,12))
        else:
            falling = hit & np.isfinite(prev) & (z+.002 <= prev)
            level = r.a.threshold(history,z)
            level[(r.neighbours(falling[None])[0]>=3) | (hit & last)] = r.io.THRESHOLD
            if k:
                nearby = r.a.s.m.pool(voltage*last,12)
                voltage = np.where(hit,np.maximum(voltage,nearby),voltage)
                voltage *= np.exp(-(k*.2-(k-1)*.2)/r.io.TAU)
            voltage += hit*(1+.2*(count-1))
            out = hit & (voltage >= level)
            voltage[out] = 0
            retain = np.exp(-.2/.4)
            history = np.where((z>=r.io.LIMIT)&(z<.26),retain*history+(1-retain),
                               np.exp(-.2/.1)*history)
        prev = z.copy()
        k += 1
        return out
    return step


def references(x):
    if x.ndim != 2 or x.shape[1]!=360 or not 2<=len(x)<=130:
        raise ValueError('Expected 2–130 scans with 360 rays')
    t = np.arange(len(x))*.2
    r.io.validate(x,t)
    return dict(raw=x<r.io.LIMIT, pair=r.a.detect(x,t,'motion_pair'),
                approach=r.detect(x,t)['approach'])


def check(x):
    expected = references(x)
    for method in (*expected,'dual'):
        step = single(method)
        actual = np.asarray([step(z) for z in x])
        ref = (np.stack([expected['approach'],expected['pair']],axis=1)
               if method=='dual' else expected[method])
        if not np.array_equal(actual[1:],ref[1:]):
            raise ValueError('Beam mismatch for '+method)
    return expected


def benchmark(name,x,repeats=8):
    refs = check(x)
    methods = [*refs,'dual']
    times = {m:[] for m in methods}
    # check() warmed each detector. Rotate order to distribute first-run effects.
    for j in range(repeats):
        for m in methods[j%4:]+methods[:j%4]:
            step = single(m)
            step(x[0])
            for z in x[1:]:
                start = perf_counter_ns()
                step(z)
                times[m].append(perf_counter_ns()-start)
    for m,values in times.items():
        med,p95 = np.percentile(values,[50,95])/1000
        print(f'{name:10} {m:9} median {med:8.2f} us | p95 {p95:8.2f} us')
        yield [name,m,len(values),round(med,3),round(p95,3)]


def summary():
    return [[name,m,len(x)-1,int(y[1:].any(1).sum()),int(y[1:].sum())]
            for name,x in cases() for m,y in check(x).items()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--recording',type=Path)
    args = parser.parse_args()
    with (HERE/'reference/summary.csv').open() as f:
        saved = list(csv.reader(f))[1:]
    if saved != [list(map(str,row)) for row in summary()]:
        raise ValueError('Synthetic reference changed')
    runs = list(cases())
    if args.recording:
        with np.load(args.recording,allow_pickle=False) as data:
            runs.append(('local',np.asarray(data['ranges'],float)))
    rows = [row for name,x in runs for row in benchmark(name,x)]
    dest = HERE/'results/timing.csv'
    dest.parent.mkdir(exist_ok=True)
    with dest.open('w',newline='') as f:
        csv.writer(f).writerows([['case','method','samples','median_us','p95_us'],*rows])
    print(f'Beam outputs verified across {len(runs)} streams after priming. Local timings in {dest}')


if __name__ == '__main__':
    main()
