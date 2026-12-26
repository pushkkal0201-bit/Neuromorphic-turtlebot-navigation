import unittest
from unittest.mock import patch
import final027 as f


class Evaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.item = next(f.p.cases())
        cls.ref = {x['mode']:x for x in f.read('EXP011','trials')[:2]}
        cls.row = f.replay(cls.item,cls.ref)

    def test_start(self):
        for mode in f.p.MODES:
            self.assertEqual(self.row[mode]['path'][0],[0,0,0])

    def test_finish(self):
        for mode in f.p.MODES:
            self.assertGreaterEqual(self.row[mode]['path'][-1][0],1.25)

    def test_seed(self):
        with self.assertRaises(ValueError):
            f.replay(self.item,dict(self.ref,raw=dict(self.ref['raw'],seed='0')))

    def test_command_check(self):
        with self.assertRaises(ValueError):
            f.replay(self.item,dict(self.ref,raw=dict(self.ref['raw'],identical='1')))

    def test_discordance(self):
        r = dict(self.row,hybrid=dict(self.row['hybrid'],outcome='STOP'))
        self.assertEqual(f.stats([r])['discordant'],1)

    def test_delta(self):
        a = f.stats([self.row])
        self.assertAlmostEqual(a['mean_delta_cm'],.25528)

    def test_count(self):
        self.assertEqual(len(list(f.p.cases())),120)

    def test_detectors(self):
        self.assertEqual(len(f.detectors()['activity']),12)

    def test_incomplete(self):
        with patch.object(f,'read',return_value=[]), self.assertRaises(ValueError):
            f.detectors()
