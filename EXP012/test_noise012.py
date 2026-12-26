import unittest
import noise012 as n
import verify012 as v


class NoiseTests(unittest.TestCase):
    def test_cases(self):
        batch = list(n.cases())
        self.assertEqual(batch, list(n.cases()))
        self.assertEqual(len({c["seed"] for c,_ in batch}),124)
        self.assertEqual(sum(c["split"]=="fresh" for c,_ in batch),84)

    def test_reflection(self):
        for mode in n.MODES[1:]:
            a,b = n.Reflex(mode),n.Reflex(mode)
            for _ in range(5):
                self.assertEqual(a.update((.28,.42)), -b.update((.42,.28)))

    def test_spike_leak(self):
        s = n.Reflex("spike")
        self.assertEqual([s.update(t) for t in [(.42,.28),(.4,.4),(.42,.28),(.42,.28)]],
                         [0.,0.,0.,.16])
        self.assertEqual((s.events,s.spikes),(3,1))

    def test_median(self):
        s = n.Reflex("median")
        for pair in ((.35,.35),(.35,.35),(.25,.45)):
            self.assertEqual(s.update(pair),0.)

    def test_gate(self):
        s = n.Reflex("instant")
        self.assertEqual(s.update((.33,.38)),-.16)
        self.assertEqual(s.update((.45,.50)),0.)
        self.assertEqual(s.update((.25,3.5)),0.)

    def test_raw_stop_during_pass(self):
        _,boxes = next(n.cases())
        def sensor(k, xyz):
            m = n.h.b.scan(xyz,boxes,k,0.)
            if k==20:
                m.ranges[95]=.17
            return m
        for mode in n.MODES:
            result, cmds = n.simulate(boxes,sensor,None if mode=="hybrid" else n.Reflex(mode))
            self.assertEqual(result["outcome"],"CLOSE_STOP")
            self.assertEqual(len(cmds),21)
            self.assertEqual(cmds[-1],(0.,0.))
            self.assertTrue(all(0<=v<=.10 and abs(w)<=.4 for v,w in cmds))

    def test_original(self):
        _,boxes = next(n.cases())
        def sensor(k, xyz):
            return n.h.b.scan(xyz,boxes,k,0.)
        self.assertEqual(n.simulate(boxes,sensor,None)[1],
                         n.prev.nav.simulate("dynamic",boxes,sensor)[1])

    def test_broken_pair(self):
        rows = v.read(n.HERE/"reference/trials.csv")
        rows[2] = rows[1]
        with self.assertRaises(ValueError):
            v.check(rows)

    def test_unsupported(self):
        with self.assertRaises(ValueError):
            n.Reflex("unknown")
