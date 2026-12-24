import unittest
import run as bench
import recovery
import trial
from EXP002.robot import OBSTACLES, clearance


class BenchmarkTests(unittest.TestCase):
    def test_design(self):
        cases = list(bench.cases())
        self.assertEqual(cases, list(bench.cases()))
        self.assertEqual(len({c["case"] for c in cases}),120)
        for c in cases:
            self.assertGreaterEqual(bench.gap(c["start"],c["circles"]),.03)
            self.assertEqual(len(c["circles"]),4)
            for i,(x,y,r) in enumerate(c["circles"]):
                self.assertGreaterEqual(min(x,y,bench.W-x,bench.H-y),r)
                for a,b,s in c["circles"][:i]:
                    self.assertGreater(bench.math.hypot(x-a,y-b),r+s)

    def test_legacy_paths(self):
        for pose in trial.STARTS.values():
            case = dict(case="old",start=pose,circles=OBSTACLES,speed=.30,
                        noise_cm=0,noise_seed=1)
            self.assertEqual(bench.gap(pose,OBSTACLES),clearance(pose))
            for mode in bench.MODES:
                trace = []
                result = bench.simulate(case,mode,trace)
                ref = (recovery.simulate(pose,True) if mode=="guarded"
                       else trial.run(pose,mode))
                self.assertEqual(result["contact"],ref[-1]["contact"])
                self.assertEqual(len(trace),len(ref))
                for p,row in zip(trace,ref):
                    for v,key in zip(p,("x","y","heading")):
                        self.assertAlmostEqual(v,row[key],places=9)

    def test_noisy_repeat(self):
        case = list(bench.cases())[-1]
        for mode in bench.MODES:
            self.assertEqual(bench.simulate(case,mode),bench.simulate(case,mode))

    def test_pairing(self):
        rows = [dict(case=i,mode=m,contact=int(m=="rule"))
                for i in range(5) for m in ("rule","guarded")]
        self.assertEqual(bench.paired(rows,"rule")["exact_p"],.0625)
        with self.assertRaises(ValueError):
            bench.paired(rows[:-1],"rule")
