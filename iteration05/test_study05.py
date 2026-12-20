import json
import unittest
from itertools import combinations
import numpy as np

from learning import (TRAIN, VALID, DEV, TEST, METHODS, MODELS, RULES, H, OUT, STARTS,
                      model, mixture, gap, forward, gradients, design, infer, observe,
                      transitions, targets)
from replay import plans, select
from audit import development, summarize
from network import initial, Frame
from control import assign


class Study05(unittest.TestCase):
    def test_journeys_disjoint(self):
        for a,b in combinations([TRAIN, VALID, DEV, TEST],2):
            self.assertFalse(set(a)&set(b))

    def test_probability_and_severity_are_different(self):
        # 50:50 full-slot rates of 24 and 0 Mbps with 3 Mbps demand.
        q = mixture(np.array(24.),np.array(0.),np.array(.5),np.array(3.))
        np.testing.assert_allclose(q,[.5,.5,.5])
        self.assertEqual(gap(q[0]*24,3),0)
        np.testing.assert_allclose(targets(np.array([12.,6.]),3.),[[.5,0,0],[.25,.5,1]])

    def test_zero_residual_is_the_radio_model(self):
        obs,demand = observe(7,'heavy',12)
        features = design(obs,demand,[.05,.95])
        zero = [np.zeros_like(p) for p in model('residual_gap',7)]
        for target in ('gap','rate'):
            base = infer('two_'+target,features,obs)
            out = infer('residual_'+target,features,obs,zero)
            np.testing.assert_allclose(out,base)

    def test_bounds_and_causality(self):
        x,d = observe(19,'light',16)
        tr = [.06,.94]
        a = design(x[:10],d[:10],tr)
        x[10:] = 0
        d[10:] = 6
        b = design(x,d,tr)
        for m in METHODS:
            params = None if m in RULES else model(m,7)
            short = infer(m,a,x[:10],params)
            long = infer(m,b,x,params)
            for l,s in zip(long,short):
                np.testing.assert_allclose(l[:3],s,atol=1e-12)
                self.assertTrue(np.all((l>=0)&(l<=1)))

    def test_assignment_equivalence(self):
        rng = np.random.default_rng(123)
        rates = rng.uniform(.2,10,(10,24,6))
        demand = np.full(24,4.)
        route = plans(gap(rates,demand[:,None]),9,.55)
        old = initial(9)
        for i,rate in enumerate(rates):
            old = assign(Frame(None,demand,rate,0.),old,.55)
            np.testing.assert_array_equal(route[i+1],old)
            np.testing.assert_array_equal(np.bincount(old),[4]*6)

    def test_development_only(self):
        rows = development()
        self.assertEqual(select(rows)[0],json.loads((OUT/'lock.json').read_text()))
        rows[0][0]=601
        with self.assertRaises(ValueError):
            select(rows)

    def test_two_output_gradient(self):
        p = model('direct_gap',42)
        rng = np.random.default_rng(17)
        x,y = rng.normal(size=(12,28)),rng.normal(size=(12,2))
        def loss():
            return np.sum((forward(x,p)[2]-y)**2)/len(y)
        for w,g in zip(p,gradients(x,y,p)):
            index = np.unravel_index(np.abs(g).argmax(),g.shape)
            orig = w[index]
            w[index] = orig+1e-6
            high = loss()
            w[index] = orig-1e-6
            low = loss()
            w[index] = orig
            self.assertAlmostEqual((high-low)/2e-6,g[index],places=6)

    def test_training_flags_only(self):
        np.testing.assert_array_equal(transitions(),json.loads((OUT/'transition.json').read_text()))

    def test_equal_capacity(self):
        for name in MODELS:
            for seed in STARTS:
                self.assertEqual(sum(x.size for x in model(name,seed)),1490)

    def test_evidence(self):
        self.assertEqual(summarize(),json.loads((OUT/'summary.json').read_text()))

    def test_fresh_grid_and_lock(self):
        from followup import FRESH, grids, choose
        from audit import read
        self.assertFalse(set(FRESH) & (set(TEST)|set(TRAIN)|set(VALID)|set(DEV)))
        dev = [[int(r['seed']),r['scene'],r['method'],int(r['start']),float(r['weight']),
                float(r['switch'])] for r in read('fine_grid.csv')]
        self.assertEqual(choose(dev,grids(development())),json.loads((OUT/'fine_lock.json').read_text()))

    def test_followup_packets_and_summary(self):
        from followup import summarize_fresh
        from audit import read
        lock = json.loads((OUT/'fine_lock.json').read_text())
        rows = []
        for r in read('fresh.csv'):
            self.assertEqual(int(r['offered']),sum(int(r[k]) for k in ('delivered','dropped','pending')))
            self.assertEqual(float(r['weight']),lock[r['method']][0])
            self.assertAlmostEqual(float(r['loss']),int(r['dropped'])/int(r['offered']))
            rows.append([int(r['seed']),r['scene'],r['method'],int(r['start']),
                         *map(float,list(r.values())[4:])])
        self.assertEqual(summarize_fresh(rows),json.loads((OUT/'fresh.json').read_text()))
