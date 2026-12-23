import csv, sys
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider, Button
from matplotlib.animation import FuncAnimation
from robot import W,H,OBSTACLES,RADIUS,ANGLES,DT,simulate,cos,sin,radians

OUT=Path(__file__).resolve().parent/'results'
OUT.mkdir(exist_ok=True)
runs=[simulate(True),simulate(False)]
for name,data in zip(['turn','straight'],runs):
    with (OUT/(name+'.csv')).open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('s x_m y_m heading_rad left_mps right_mps left_m front_m right_m clearance_m contact'.split())
        writer.writerows(data)
    print(f'{name} | end {data[-1][0]:.2f} s | contact {data[-1][-1]} | minimum clearance {min(r[-2] for r in data):.3f} m')

navy='#142f49'
colors=['#1c72ad','#c55122','#008473']
plt.rcParams.update({'text.color':navy,'axes.labelcolor':navy,'font.size':10})
fig=plt.figure(figsize=(11,6),facecolor='#f6f8fa')
fig.text(.06,.92,'02   /   Robot motion and range sensing',size=19,weight='bold')
label=fig.text(.06,.845,'',size=12)
room=fig.add_axes([.06,.245,.43,.54])
chart=fig.add_axes([.575,.28,.38,.465])
def draw(index):
    frames=runs[case]
    k=min(int(index),len(frames)-1)
    row=frames[k]
    t,x,y,h=row[:4]
    title=['Scripted left turn','Straight drive'][case]
    label.set_text(f'{title}    /    {t:.2f} s    /    '+('Contact detected' if row[-1] else f'Nearest clearance {row[-2]:.2f} m'))
    room.clear()
    room.set(xlim=(0,W),ylim=(0,H),aspect='equal',xlabel='x (m)',ylabel='y (m)')
    room.grid(alpha=.15)
    for cx,cy,r in OBSTACLES:
        room.add_patch(plt.Circle((cx,cy),r,color=navy))
    room.plot(*zip(*[v[1:3] for v in frames]),'--',color='#b1bec8')
    room.plot(*zip(*[v[1:3] for v in frames[:k+1]]),color=navy,lw=2)
    for offset,d,c in zip(ANGLES,row[6:9],colors):
        a=h+radians(offset)
        room.plot([x,x+d*cos(a)],[y,y+d*sin(a)],color=c,lw=2,marker='o',ms=4)
    room.add_patch(plt.Circle((x,y),RADIUS,color=navy,zorder=4))
    room.plot([x,x+RADIUS*cos(h)],[y,y+RADIUS*sin(h)],color='white',lw=2,zorder=5)
    chart.clear()
    for j,(name,c) in enumerate(zip(['Left','Front','Right'],colors)):
        chart.plot([r[0] for r in frames],[r[6+j] for r in frames],label=name,color=c,lw=2)
        chart.scatter(t,row[6+j],color=c,zorder=5)
    if case==0:
        chart.axvspan(3,5,color=navy,alpha=.06)
    chart.axvline(t,color=navy,lw=1,ls=':')
    chart.set(xlim=(0,frames[-1][0]),ylim=(0,3.6),xlabel='Time (s)',ylabel='Range from centre (m)')
    chart.legend(ncol=3,loc='upper left',frameon=False)
    chart.grid(alpha=.15)
    fig.canvas.draw_idle()

for case,k,name in [(1,259,'straight'),(0,150,'turn')]:
    draw(k)
    fig.savefig(OUT/(name+'.png'),dpi=135,bbox_inches='tight')

if '--save-only' not in sys.argv:
    slider=Slider(fig.add_axes([.12,.11,.48,.04]),'Time (s)',0,8,valinit=3,valstep=DT,valfmt='%.2f')
    play=Button(fig.add_axes([.69,.10,.11,.065]),'Play')
    switch=Button(fig.add_axes([.81,.10,.15,.065]),'Switch run')
    running=False
    def toggle(event):
        global running
        if slider.val>=runs[case][-1][0]:
            slider.set_val(0)
        running=not running
        play.label.set_text('Pause' if running else 'Play')
    def swap(event):
        global case,running
        running=False
        play.label.set_text('Play')
        case=1-case
        slider.valmax=runs[case][-1][0]
        slider.ax.set_xlim(0,slider.valmax)
        slider.set_val(0)
    def tick(_):
        global running
        if running:
            nxt=min(slider.val+.10,slider.valmax)
            if nxt>=slider.valmax:
                running=False
                play.label.set_text('Play')
            slider.set_val(nxt)
    slider.on_changed(lambda s:draw(round(s/DT)))
    play.on_clicked(toggle)
    switch.on_clicked(swap)
    animation=FuncAnimation(fig,tick,interval=100,cache_frame_data=False)
    plt.show()
