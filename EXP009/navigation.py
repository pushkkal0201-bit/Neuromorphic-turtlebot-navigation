"""Offline feedback experiment using EXP008 worlds and EXP006H stop checks."""
from collections import deque
from math import cos, sin, radians
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"EXP008"))
import robustness as old
from robustness import h

MODES = ("path_gate","locked","same_side","dynamic")
HEADINGS = np.array([.68,.74,.80,.86,.92])
CANDIDATES = np.r_[HEADINGS,-HEADINGS]
UNIT = np.stack((np.cos(CANDIDATES),np.sin(CANDIDATES)),axis=1)


def scores(msg,pose):
    """Clearance to straight candidate segments using current scan only."""
    raw=np.asarray(msg.ranges)
    finite=np.isfinite(raw)
    x,_,yaw=pose
    ang=msg.angle_min+np.flatnonzero(finite)*msg.angle_increment+yaw
    dx=raw[finite]*np.cos(ang)-h.b.OFFSET*cos(yaw)
    dy=raw[finite]*np.sin(ang)-h.b.OFFSET*sin(yaw)
    # Limit prediction to the finish plane with a short forward buffer.
    extent=np.minimum(2.5,np.maximum(0,1.25-x)/UNIT[:,0]+.12)
    along=UNIT[:,0,None]*dx+UNIT[:,1,None]*dy
    dist=np.clip(along,0,extent[:,None])
    sq=(dx*dx+dy*dy)+dist*(dist-2*along)
    margin=np.sqrt(np.maximum(0,sq.min(axis=1,initial=3.5**2)))
    # The inherited pass guard also needs the central beam clear on approach.
    lateral=np.abs(UNIT[:,0,None]*dy-UNIT[:,1,None]*dx)
    blocks=((along>0)&(along<extent[:,None]+.68)&
            (lateral<np.minimum(.08,along*.085))).any(axis=1)
    return np.minimum(margin,.48)-.20*blocks-.14*np.abs(np.abs(CANDIDATES)-.8)


class Planner:
    def __init__(self,mode,sign):
        if mode not in MODES[1:] or sign not in (-1,1):
            raise ValueError("Invalid planner configuration")
        self.mode=mode
        self.sign=sign
        self.target=.8*sign
        self.history=deque(maxlen=3)
        self.changes=0
        self.flipped=False

    def update(self,values,k,passing):
        self.history.append(values)
        if k>0 and self.mode=="locked":
            return
        if not passing and k!=1 and k!=0:
            return
        filtered=np.median(self.history,axis=0)
        current=int(np.argmin(abs(CANDIDATES-self.target)))
        # Permit one reversal at 0.08 rad, inside the original turn guard.
        if self.mode=="dynamic" and k==1:
            other=filtered[CANDIDATES*self.sign<0].max()
            ours=filtered[CANDIDATES*self.sign>0].max()
            if other>ours+.055:
                self.sign*=-1
                self.flipped=True
        eligible=CANDIDATES*self.sign>0
        best=int(np.argmax(np.where(eligible,filtered,-np.inf)))
        if not eligible[current] or filtered[best]>filtered[current]+(.018 if passing else .005):
            self.target=float(CANDIDATES[best])
            self.changes+=int(k>0)


def width(msg):
    # Raw sector medians are already available to the simulator. Hold wide
    # activation briefly via the caller when an extra beam approaches trigger.
    values,_=h.g.sectors(msg)
    return 7 if min(values[3:])<=.52 else 3


def simulate(mode,boxes,scan):
    if mode=="path_gate":
        result,commands=old.simulate(mode,boxes,scan)
        return dict(result,changes=0,flipped=False,wide_frames=(result["inputs"]-3*result["active"])//4),commands
    msg=scan(0,(0.,0.,0.))
    values,_=h.g.sectors(msg)
    first=h.choose(values)
    left,right=old.margins(msg)
    turn=first["turn"] if abs(left-right)<=.04 else ("LEFT" if left>right else "RIGHT")
    planner=Planner(mode,1 if turn=="LEFT" else -1)
    trial=h.Trial(30,7)
    trial.phase="TURN"
    trial.boxes=boxes
    inputs,motor,active,wide=7,first["motor_spikes"],1,1
    minimum=float("inf")
    commands=[]
    x=y=yaw=0.
    hold=0
    for k in range(127):
        pose=(x,y,yaw)
        msg=scan(k,pose)
        minimum=min(minimum,h.b.clearance(pose,boxes))
        passing=trial.phase in ("SETTLE","PASS")
        if k==0 or (mode!="locked" and (k==1 or passing)):
            planner.update(scores(msg,pose),k,passing)
        if passing:
            hold=3 if width(msg)==7 else max(0,hold-1)
        trial.n=7 if hold else 3
        trial.sign=planner.sign
        try:
            row=trial.step(msg,pose)
        except h.Abort as exc:
            outcome=str(exc)
            break
        inputs+=row["inputs"]
        active+=int(row["inputs"]>0)
        wide+=int(row["inputs"]==7)
        motor+=row["left_spikes"]+row["right_spikes"]
        v,w=row["linear"],row["angular"]
        if trial.phase=="PASS":
            brake=.12*(row["left_spikes"]-row["right_spikes"])
            w=max(-.20,min(.20,.9*(planner.target-yaw)+brake))
        commands.append((v,w))
        if trial.phase in h.TERMINAL:
            outcome=trial.phase
            break
        x+=h.b.DT*v*cos(yaw)
        y+=h.b.DT*v*sin(yaw)
        yaw+=h.b.DT*w
    else:
        raise RuntimeError("Unterminated trial")
    return dict(mode=mode,initial=turn,override=turn!=first["turn"],initial_inputs=7,
                outcome=outcome,seconds=round(k*h.b.DT,1),gap_cm=round(100*minimum,5),
                inputs=inputs,motor=motor,active=active,wide_frames=wide,
                changes=planner.changes,flipped=planner.flipped),commands
