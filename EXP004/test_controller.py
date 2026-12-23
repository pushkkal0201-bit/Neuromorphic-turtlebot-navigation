import unittest
import math
from controller import Controller, Motor, latency, CRUISE, MODEL, RADIUS
from trial import run, STARTS, START
from EXP003.encoding import codebook, GRID

class ControllerTests(unittest.TestCase):
    def test_encoder(self):
        expected = codebook()['Latency'].tokens
        self.assertEqual([latency(g+RADIUS) for g in GRID],expected.tolist())

    def test_bad_range(self):
        for val in [-1,math.nan,math.inf]:
            with self.assertRaises(ValueError):
                latency(val)

    def test_membrane_leak(self):
        m=Motor()
        self.assertEqual(m.step([(100,10)]),[])
        self.assertAlmostEqual(m.v,MODEL.rest+10*math.exp(-10/60))
        self.assertEqual(m.step([(10,10)]),[1.])
        self.assertEqual(m.v,MODEL.reset)

    def test_open_space(self):
        c=Controller()
        for _ in range(8):
            self.assertEqual(c.step([3,3,3])[0],(CRUISE,CRUISE))

    def test_steers_away(self):
        left,right=Controller().step([.25,2,2])[0]
        self.assertGreater(left,right)
        self.assertEqual(Controller().step([2,2,.25])[0],(right,left))

    def test_front_latch(self):
        c=Controller()
        c.step([1.5,.6,1])
        self.assertEqual(c.turn,0)
        c.step([1,.9,1.5])
        self.assertEqual(c.turn,0)
        c.step([1,1.25,1.5])
        self.assertIsNone(c.turn)

    def test_one_frame_delay(self):
        rows=run(STARTS['close_start'])
        self.assertEqual(rows[0]['left_mps'],CRUISE)
        self.assertLess(rows[1]['left_mps'],CRUISE)

    def test_straight(self):
        self.assertAlmostEqual(run(START,'straight')[-1]['t_s'],5.18)

    def test_reference_approach(self):
        rows=run(START)
        self.assertFalse(rows[-1]['contact'])
        self.assertEqual(len(rows),601)
        self.assertGreater(min(r['clearance_m'] for r in rows),.2)

    def test_close_start_failure(self):
        self.assertTrue(run(STARTS['close_start'])[-1]['contact'])

    def test_bounds(self):
        for pose in STARTS.values():
            for mode in ['snn','straight','rule']:
                rows=run(pose,mode)
                for r in rows:
                    for key in ['left_mps','right_mps']:
                        self.assertTrue(-.131 <= r[key] <= CRUISE)
                self.assertFalse(any(r['contact'] for r in rows[:-1]))

    def test_determinism(self):
        self.assertEqual(run(START), run(START))
