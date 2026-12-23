"""Run from the EXP001 directory. Generates CSV files and a figure."""
from pathlib import Path
import csv
from dataclasses import replace
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.neurons.lif import LIF

OUT=Path(__file__).resolve().parent/'results'
BASE=LIF()
CURRENTS=[0.5,1,1.5,2,3,5]

def measure(p,i,dt=.1,method='euler'):
    _,_,s=p.simulate(i,dt=dt,method=method)
    theory=1000/p.interval(i)
    observed=1000/np.diff(s).mean() if len(s)>1 else (0 if theory==0 else None)
    error=100*abs(observed-theory)/theory if theory and observed is not None else None
    return dict(current_nA=i,method=method,dt_ms=dt,spikes_1s=len(s),
                first_ms=s[0] if len(s) else None,interval_rate_Hz=observed,
                theory_Hz=theory,absolute_relative_error_pct=error)

def save(name,rows):
    with (OUT/(name+'.csv')).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

def main():
    OUT.mkdir(exist_ok=True)
    rows=[measure(BASE,i) for i in CURRENTS]
    save('baseline',rows)
    for row in rows:
        print('{current_nA:g} nA | {spikes_1s} spikes | {interval_rate_Hz:.3f} Hz vs {theory_Hz:.3f} Hz'.format(**row))
    sweep=[]
    for key,values in {'tau':[10,20,40],'threshold':[-55,-50,-45],'refractory':[0,2,5]}.items():
        for v in values:
            p=replace(BASE,**{key:v})
            for i in CURRENTS:
                sweep.append(dict(parameter=key,value=v,**measure(p,i)))
    save('sensitivity',sweep)
    steps=[1,.5,.2,.1,.05,.02,.01]
    comparison=[measure(BASE,i,dt,m) for m in ['euler','exponential']
                for dt in steps for i in [2,3,5]]
    save('timestep',comparison)
    plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,
                     'axes.titleweight':'bold','axes.titlelocation':'left',
                     'text.color':'#162d46','axes.labelcolor':'#162d46'})
    fig,((a,b),(c,d))=plt.subplots(2,2,figsize=(11,7),layout='constrained')
    colors=['#667788','#008678','#c04a20']
    for i,col in zip([1.5,2,3],colors):
        t,v,s=BASE.simulate(i,duration=100)
        a.plot(t,v,color=col,label=f'{i:g} nA')
    a.axhline(-50,color='#344158',ls='--',lw=1)
    a.set(title='A   Membrane voltage',xlabel='Time (ms)',ylabel='Voltage (mV)',xlim=(0,100),ylim=(-66,-46))
    a.legend(ncol=3,frameon=False,loc='upper right',fontsize=9)
    for k,i in enumerate(CURRENTS):
        s=BASE.simulate(i,duration=200)[2]
        b.vlines(s,k-.29,k+.29,color='#008678')
    b.set(yticks=range(6),yticklabels=CURRENTS,xlim=(0,200),ylim=(-.6,5.6),
          title='B   Spike times',xlabel='Time (ms)',ylabel='Current (nA)')
    grid=np.linspace(0,5,501)
    c.plot(grid,[1000/BASE.interval(i) for i in grid],color='#162d46',label='Continuous solution')
    c.scatter(CURRENTS,[r['interval_rate_Hz'] for r in rows],color='#c04a20',zorder=3,label='Euler, 0.1 ms')
    c.axvline(BASE.critical_current,ls=':',color='#667788')
    c.set(title='C   Firing begins above 1.5 nA',xlabel='Current (nA)',ylabel='Firing rate (Hz)')
    c.legend(frameon=False)
    for m,col in zip(['euler','exponential'],colors[1:]):
        errors=[max(r['absolute_relative_error_pct'] for r in comparison if r['method']==m and r['dt_ms']==dt) for dt in steps]
        d.semilogx(steps,errors,'o-',color=col,label=m.capitalize())
    d.set(title='D   Largest rate error at 2, 3 and 5 nA',xlabel='Time step (ms, log scale)',ylabel='Absolute relative error (%)')
    d.legend(frameon=False)
    fig.savefig(OUT/'overview.png',dpi=165)
    plt.close(fig)

if __name__=='__main__':
    main()
