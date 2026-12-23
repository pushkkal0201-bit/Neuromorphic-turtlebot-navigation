import unittest
import numpy as np
from encoding import GRID, FRAME, NEURON, codebook, current, train
from run import benchmark, replay


class EncodingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = codebook()

    def test_lif_boundary(self):
        self.assertEqual(current(2), NEURON.critical_current)
        self.assertEqual(len(train(2)), 0)

    def test_first_event_against_analytic_solution(self):
        for gap in (0, .65, 1.2, 1.8):
            exact = NEURON.interval(current(gap))
            self.assertTrue(-1e-9 <= train(gap)[0]-exact <= .10000001)

    def test_count_prefix(self):
        for i in range(0, len(GRID), 25):
            spikes=train(GRID[i])
            self.assertEqual(self.book['Rate 20'].tokens[i], (spikes<=FRAME).sum())
            self.assertEqual(self.book['Rate 100'].tokens[i],len(spikes))

    def test_monotonic_decoding(self):
        for enc in self.book.values():
            self.assertTrue((np.diff(enc.decoded)>=0).all())

    def test_latency(self):
        enc=self.book['Latency']
        ticks,decoded,events=enc.read([0,1,2])
        np.testing.assert_array_equal(ticks,[10,100,190])
        np.testing.assert_array_equal(events,[1,1,1])
        self.assertLess(np.max(abs(enc.decoded-GRID)),.006)

    def test_population_edges(self):
        np.testing.assert_array_equal(self.book['Population'].read([0,.249,.25,2])[0],[0,0,1,7])

    def test_clip_and_invalid(self):
        for enc in self.book.values():
            np.testing.assert_array_equal(enc.read([-1,5])[0],enc.read([0,2])[0])
            with self.assertRaises(ValueError):
                enc.read(np.nan)

    def test_replay(self):
        straight=replay(self.book,False)
        turn=replay(self.book,True)
        self.assertEqual(len(straight),260*3)
        self.assertEqual(len(turn),401*3)
        self.assertEqual(straight[-2]['radial_gap_m'],0)
        self.assertAlmostEqual(turn[3*150+1]['radial_gap_m'],.65)
        self.assertAlmostEqual(turn[3*250+1]['radial_gap_m'],1.85)
        self.assertNotIn('Rate 100_token',straight[0])

    def test_noise_reproducibility(self):
        scores=benchmark(self.book)
        self.assertEqual(len(scores),16)
        self.assertEqual(scores,benchmark(self.book))
        for row in scores:
            self.assertTrue(0<=row['missed_pct']<=100)
            self.assertTrue(0<=row['false_alarm_pct']<=100)

    def test_spike_examples(self):
        from run import examples
        rows=examples(self.book)
        self.assertEqual(len(rows),16)
        for r in rows:
            times=list(map(float,r['spike_times_ms'].split()))
            self.assertEqual(len(times),r['count'])
            self.assertTrue(all(0<t<=(100 if r['code']=='Rate 100' else FRAME) for t in times))
