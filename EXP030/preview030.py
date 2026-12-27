"""No ROS. Ideal kinematics and noiseless two-box rays, not Gazebo evidence."""
from continuous030 import Abort, Controller, DT, TRACK, ranges, twist
from EXP002.robot import move
import benchmark as b


def preview(side):
    if side not in (-1,1):
        raise ValueError('Expected +1 or -1')
    boxes=[(x-.2,y) for x,y in b.scene('near',side,.5,.5)]
    brain=Controller()
    pose=(0.,0.,0.)
    minimum=3.5
    for i in range(1251):
        if i%10==0:
            scan=b.scan(pose,boxes,i//10,0.)
            minimum=min(minimum,min(scan.ranges))
            try:
                z,_=ranges(scan)
            except Abort as error:
                return str(error),i*DT,pose,minimum
        x,y,_=pose
        if abs(y)>1.5 or x<-.20 or x>1.35:
            return 'Travel bound',i*DT,pose,minimum
        if i==1250:
            return 'TIMEOUT',i*DT,pose,minimum
        if x>=1.25:
            return 'FINISH',i*DT,pose,minimum
        v,w=twist(brain.step(z)[0])
        pose=move(pose,v-w*TRACK/2,v+w*TRACK/2,DT)


if __name__=='__main__':
    for side in (1,-1):
        status,t,(x,y,_),d=preview(side)
        print(f"near-{'left' if side==1 else 'right'} | {status} | {t:.2f} s | x={x:.3f} y={y:.3f} m | nearest sampled ray {d:.3f} m")
