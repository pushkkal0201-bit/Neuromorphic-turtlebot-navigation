"""Planar differential drive. Distances in metres, angles in radians."""
from math import sin, cos, hypot, pi, sqrt, radians

W, H = 4., 3.
RADIUS, TRACK = .15, .26
OBSTACLES = [(2.5,1.,.3), (3.2,2.25,.25)]
START = (.5,1.,0.)
DT = .02
ANGLES = (45,0,-45)

def move(pose, left, right, dt):
    """Integrate a constant wheel-speed command over one time step."""
    x,y,h = pose
    v = (left+right)/2
    omega = (right-left)/TRACK
    if abs(omega)<1e-12:
        return x+v*dt*cos(h), y+v*dt*sin(h), h
    end = h+omega*dt
    return (x+v/omega*(sin(end)-sin(h)),
            y+v/omega*(cos(h)-cos(end)), end)

def ray(pose, angle, obstacles=OBSTACLES):
    """Closest wall or circle along a ray from the sensor at the centre."""
    x,y,h = pose
    dx,dy = cos(h+radians(angle)), sin(h+radians(angle))
    hits = []
    for p,d,limit in [(x,dx,W),(y,dy,H)]:
        if abs(d)>1e-12:
            hits.append(((limit if d>0 else 0)-p)/d)
    for cx,cy,r in obstacles:
        projection = (cx-x)*dx+(cy-y)*dy
        cross = (cx-x)*dy-(cy-y)*dx
        if projection>0 and abs(cross)<=r:
            hits.append(projection-sqrt(max(0,r*r-cross*cross)))
    return min(hits)

def clearance(pose):
    x,y,_ = pose
    return min(x,W-x,y,H-y,*(hypot(x-a,y-b)-r for a,b,r in OBSTACLES))-RADIUS

def command(k, turn):
    # 3 s forward, 2 s pivot through 90 degrees, 3 s forward.
    if turn and 150<=k<250:
        speed=TRACK*pi/8
        return -speed,speed
    return .3,.3

def simulate(turn):
    pose=START
    rows=[]
    for k in range(401):
        gap=clearance(pose)
        contact=gap<=1e-10
        left,right=(0,0) if contact or k==400 else command(k,turn)
        rows.append((k*DT,*pose,left,right,*(ray(pose,a) for a in ANGLES),gap,contact))
        if contact:
            break
        pose=move(pose,left,right,DT)
    return rows
