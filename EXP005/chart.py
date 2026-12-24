"""Visual diagnostics for the paired trials."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from EXP002.robot import RADIUS, W, H


def plot(simulate, summary, rows, layouts, destination):
    ink = "#193349"
    fig,(ax,room) = plt.subplots(1,2,figsize=(12,5),layout="constrained")
    fig.suptitle("EXP-005    /    Obstacle avoidance across 120 matched starts",
                 color=ink,weight="bold",size=17)
    ax.set_title("Contacts per controller",loc="left",color=ink,pad=14)
    counts = [r["contacts"] for r in summary[:3]]
    ax.barh([2,1,0],counts,color=["#ac4826","#4269a2","#008477"],height=.52)
    ax.set_yticks([2,1,0],["Rule","SNN","SNN + recovery"])
    ax.set_xlim(0,max(counts+[1])*1.25)
    for y,n in zip([2,1,0],counts):
        ax.text(n+.15,y,str(n),va="center",weight="bold",color=ink)
    ax.spines[["top","right","left"]].set_visible(False)
    ax.set_xlabel("Trials with contact")
    failure = next((r for r in rows if r["mode"]=="guarded" and r["contact"]),None)
    case = next((c for c in layouts if failure and c["case"]==failure["case"]),layouts[0])
    trace = []
    stats = simulate(case,"guarded",trace)
    room.set_title(f"Guarded SNN   /   {case['case']}   /   {stats['seconds']:.2f} s",
                   loc="left",color=ink,pad=14)
    for a,b,r in case["circles"]:
        room.add_patch(plt.Circle((a,b),r,color=ink))
    for pose,color,label in [(trace[0],"#008477","Start"),(trace[-1],"#cf5223","End")]:
        room.add_patch(plt.Circle(pose[:2],RADIUS,color=color,alpha=.7,label=label))
    room.plot(*zip(*(p[:2] for p in trace)),color=ink,lw=1.5)
    room.set(xlim=(0,W),ylim=(0,H),aspect="equal",xlabel="x (m)",ylabel="y (m)")
    room.legend(loc="upper center",bbox_to_anchor=(.5,-.16),ncol=2,frameon=False)
    fig.savefig(destination,dpi=160)
    plt.close(fig)
