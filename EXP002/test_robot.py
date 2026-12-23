import unittest
from math import pi, sqrt
from robot import START, TRACK, move, ray, clearance, simulate

class RobotTest(unittest.TestCase):
    def test_straight(self):
        self.assertAlmostEqual(move(START,.3,.3,3)[0],1.4)
    def test_pivot(self):
        x,y,h=move(START,-TRACK*pi/8,TRACK*pi/8,2)
        self.assertEqual((x,y),START[:2])
        self.assertAlmostEqual(h,pi/2)
    def test_arc(self):
        x,y,h=move((0,0,0),0,TRACK,pi/2)
        self.assertAlmostEqual(x,TRACK/2)
        self.assertAlmostEqual(y,TRACK/2)
    def test_nearest(self):
        self.assertAlmostEqual(ray(START,0),1.7)
    def test_behind(self):
        self.assertAlmostEqual(ray(START,180),.5)
    def test_diagonal(self):
        self.assertAlmostEqual(ray(START,-45),sqrt(2))
    def test_wall(self):
        self.assertAlmostEqual(clearance((.15,1,0)),0)
    def test_collision(self):
        end=simulate(False)[-1]
        self.assertTrue(end[-1])
        self.assertAlmostEqual(end[0],5.18)
    def test_turn(self):
        path=simulate(True)
        self.assertAlmostEqual(path[150][7],.8)
        self.assertAlmostEqual(path[250][7],2)
        self.assertAlmostEqual(path[-1][2],1.9)
        self.assertTrue(all(row[-2]>0 for row in path))
