import unittest
from unittest.mock import patch
import numpy as np
import bench026 as b


class BenchmarkTests(unittest.TestCase):
    def test_shape(self):
        for shape in [(1,360),(2,359),(131,360),(360,)]:
            with self.assertRaises(ValueError):
                b.check(np.ones(shape))

    def test_invalid_method(self):
        with self.assertRaises(ValueError):
            b.single('unknown')

    def test_clear(self):
        self.assertFalse(any(y.any() for y in b.check(np.ones((4,360))).values()))

    def test_wrap(self):
        x = np.ones((3,360))
        x[0,-1] = x[1,1] = .16
        self.assertTrue(b.check(x)['pair'][1,1])

    def test_reset(self):
        z = np.ones(360)
        z[10] = .17
        step = b.single('pair')
        self.assertFalse(step(z).any())
        self.assertTrue(step(z)[10])
        self.assertFalse(b.single('pair')(z).any())

    def test_mismatch(self):
        with patch.object(b,'single',return_value=lambda z: np.zeros(360,bool)):
            with self.assertRaisesRegex(ValueError,'Beam mismatch'):
                b.check(np.full((5,360),.17))

    def test_priming(self):
        rows = list(b.benchmark('test',np.ones((5,360)),4))
        self.assertEqual([row[2] for row in rows],[16]*4)

    def test_panel(self):
        panel = [a for a in b.summary() if a[0]=='panel']
        self.assertEqual([a[3:] for a in panel],[[72,864]]*3)

    def test_random(self):
        x = np.random.default_rng(9).uniform(.14,.28,(64,360))
        b.check(x)
