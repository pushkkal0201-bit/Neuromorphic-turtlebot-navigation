import unittest
import numpy as np
from src.neurons.lif import LIF

class TestLIF(unittest.TestCase):
    def test_rest(self):
        np.testing.assert_allclose(LIF().simulate(0)[1],-65)

    def test_boundary(self):
        p=LIF()
        self.assertEqual(p.critical_current,1.5)
        for i in [0.5,1,1.5]:
            self.assertEqual(p.simulate(i)[2].size,0)
            self.assertTrue(np.isinf(p.interval(i)))

    def test_subthreshold_trace(self):
        t,v,_=LIF().simulate(1,method="exponential")
        np.testing.assert_allclose(v,-55-10*np.exp(-t/20))

    def test_first_spike(self):
        exact=20*np.log(4)
        for method in ["euler","exponential"]:
            _,v,s=LIF().simulate(2,method=method)
            self.assertLess(abs(s[0]-exact),0.101)
            self.assertEqual(v[round(s[0]/0.1)],-65)

    def test_hold(self):
        p=LIF(refractory=2)
        s=p.simulate(3,method="exponential")[2]
        self.assertAlmostEqual(s[1]-s[0],s[0]+2)
        self.assertAlmostEqual(p.interval(3),20*np.log(2)+2)

    def test_monotonic(self):
        counts=[len(LIF().simulate(i)[2]) for i in [1.51,2,3,5]]
        self.assertTrue(np.all(np.diff(counts)>0))

    def test_convergence(self):
        p=LIF()
        error=lambda dt: abs(p.simulate(2,dt=dt)[2][0]-p.interval(2))
        self.assertLess(error(.01),error(1))

    def test_invalid(self):
        with self.assertRaises(ValueError): LIF(tau=0)
        with self.assertRaises(ValueError): LIF().simulate(2,dt=0)
