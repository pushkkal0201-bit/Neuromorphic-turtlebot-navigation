"""Run from EXP003. No network, GPU or graphical interface required."""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from encoding import codebook, train, GRID, SPAN, RADIUS, FRAME
from EXP002.robot import simulate

OUT = Path(__file__).resolve().parent / 'results'
SEED = 20261223
NOISE = [0, .02, .05, .10]
ALERT = .65  # at the EXP002 start of pivot, only a diagnostic threshold


def write(name, rows):
    with (OUT/name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def benchmark(book):
    rng = np.random.default_rng(SEED)
    truth = rng.uniform(0, SPAN, 10000)
    noise = rng.standard_normal(truth.size)
    data = []
    for sigma in NOISE:
        for name, encoder in book.items():
            _, estimate, spikes = encoder.read(truth + sigma*noise)
            err = abs(estimate-truth)
            data.append(dict(code=name, sigma_m=sigma, levels=len(encoder.levels),
                             mae_cm=100*err.mean(), p95_cm=100*np.percentile(err,95),
                             spikes_per_reading=spikes.mean(),
                             missed_pct=100*(estimate[truth<=ALERT]>ALERT).mean(),
                             false_alarm_pct=100*(estimate[truth>ALERT]<=ALERT).mean()))
    return data


def examples(book):
    """Export actual spike times for four constant distances."""
    rows=[]
    for gap in (.10, .65, 1.20, 1.80):
        for name, enc in book.items():
            token, _, _ = enc.read(gap)
            channel = int(token) if name=='Population' else 0
            if name.startswith('Rate'):
                events = train(gap)[:int(token)]
            else:
                events = [float(token)/10 if name=='Latency' else 1.]
            rows.append(dict(gap_m=gap, code=name, channel=channel, count=len(events),
                             spike_times_ms=' '.join(f'{s:.1f}' for s in events)))
    return rows


def replay(book, turn):
    rows = []
    for sample in simulate(turn):
        for beam, distance in zip(('left','front','right'),sample[6:9]):
            gap = max(0.,distance-RADIUS)
            row = dict(time_s=sample[0], beam=beam, range_m=distance,
                       radial_gap_m=gap, clipped_m=min(SPAN,gap), contact=sample[-1])
            for name, enc in book.items():
                if name=='Rate 100':
                    continue  # not a 20 ms live reading
                token, estimate, _ = enc.read(gap)
                row[name+'_token'] = int(token)
                row[name+'_m'] = float(estimate)
            rows.append(row)
    return rows


def plot(book, scores, straight):
    colors = ['#af4422','#53647e','#007973','#6246a0']
    fig, axes = plt.subplots(2,2,figsize=(12,8), layout='constrained')
    fig.suptitle('EXP-003   /   How much range information fits in 20 ms?',
                 fontsize=17,weight='bold',color='#162f49')
    a,b,c,d = axes.flat
    for i,gap in enumerate([.10,.65,1.20,1.80]):
        s = train(gap)
        a.vlines(s,i-.29,i+.29,color=colors[0],lw=2)
    a.axvspan(0,FRAME,color='#dae9f3')
    a.set(xlim=(0,100),ylim=(-.5,3.5),yticks=range(4),yticklabels=['0.10','0.65','1.20','1.80'],
          ylabel='Radial gap (m)',xlabel='Time after reset (ms)',title='A   LIF spikes · first frame shaded')
    front = [r for r in straight if r['beam']=='front']
    t = [r['time_s'] for r in front]
    d.plot(t,[r['radial_gap_m'] for r in front],color='black',lw=3,label='Input')
    for (name,enc),color in zip(book.items(), colors):
        b.plot(GRID,enc.decoded,color=color,label=name,lw=1.6)
        c.plot(np.array(NOISE)*100,[r['mae_cm'] for r in scores if r['code']==name],
               'o-',color=color,label=name)
        if name!='Rate 100':
            d.plot(t,[r[name+'_m'] for r in front],color=color,label=name,lw=1.7)
    b.set(xlabel='Input gap (m)',ylabel='Decoded gap (m)',title='B   Distance recovered from each code')
    c.set(xlabel='Sensor noise, standard deviation (cm)',ylabel='Mean absolute error (cm)',title='C   Matched noisy readings')
    d.set(xlabel='Simulation time (s)',ylabel='Front gap (m)',title='D   Straight drive · 20 ms frames')
    for ax in axes.flat:
        ax.spines[['top','right']].set_visible(False)
        ax.grid(alpha=.14)
        if ax!=a:
            ax.legend(frameon=False,fontsize=9,ncol=2)
    fig.savefig(OUT/'overview.png',dpi=150)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    book=codebook()
    scores=benchmark(book)
    straight=replay(book,False)
    write('benchmark.csv',scores)
    write('examples.csv',examples(book))
    write('straight.csv',straight)
    write('turn.csv',replay(book,True))
    plot(book,scores,straight)
    print('Noiseless input | 10,000 held-out distances')
    for row in scores[:4]:
        print('{code:12} {levels:3} levels | MAE {mae_cm:6.2f} cm | {spikes_per_reading:.2f} spikes/sample'.format(**row))
    print('Saved',OUT)


if __name__=='__main__':
    main()
