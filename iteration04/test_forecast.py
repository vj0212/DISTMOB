import unittest
from itertools import combinations
import numpy as np

from forecast import (TRAIN, VALID, DEV, TEST, METHODS, H, actual, observe, predict,
                      load_model, windows, forward, gradients)
from evaluate import select, simulate
from evidence import read, analyze
from packets import arrivals
from network import full_rate


class ForecastTests(unittest.TestCase):
    def test_disjoint_whole_journeys(self):
        for a,b in combinations([TRAIN, VALID, DEV, TEST], 2):
            self.assertFalse(set(a) & set(b))

    def test_window_alignment(self):
        obs, _ = observe(17, 'light', 12)
        x = windows(obs[:-1]).reshape(12-H,24,6,3,H)
        np.testing.assert_allclose(x[-1,0,0,0]*10+8, obs[3:11,0,0,0])
        np.testing.assert_allclose(x[0,0,0,2]*.5+.5, obs[:8,0,0,2])

    def test_no_future_input(self):
        obs, _ = observe(55, 'heavy', 20)
        params = load_model()
        for m in METHODS:
            short = predict(obs[:10], 'heavy', m, params)
            altered = obs.copy()
            altered[10:] = 0
            long = predict(altered, 'heavy', m, params)
            np.testing.assert_allclose(short, long[:3], atol=1e-11)
            self.assertTrue(np.all((long >= 0) & (long <= 24)))

    def test_measurement_age(self):
        obs, _ = observe(4, 'light', 12)
        for m, start in [('stale',H-2),('reactive',H-1)]:
            np.testing.assert_allclose(predict(obs[:-1], 'light', m, None),actual(obs[start:start+4]))

    def test_markov_mixture(self):
        obs = np.zeros((H,24,6,3))
        obs[-1,:,:,2] = 1
        expected = .16*full_rate(0) + .84*full_rate(-10*np.log10(2))
        np.testing.assert_allclose(predict(obs,'light','markov',None),expected)

    def test_gradient_by_finite_difference(self):
        rng = np.random.default_rng(3)
        x, y = rng.normal(size=(8,24)), rng.normal(size=(8,1))
        params = load_model()
        def loss():
            return np.mean((forward(x,params)[-1]-y)**2)
        for param, grad in zip(params,gradients(x,y,params)):
            index = np.unravel_index(np.abs(grad).argmax(), grad.shape)
            old = param[index]
            param[index] = old + 1e-6
            plus = loss()
            param[index] = old - 1e-6
            minus = loss()
            param[index] = old
            self.assertAlmostEqual((plus-minus)/2e-6, grad[index], places=6)

    def test_lock_rejects_confirmation(self):
        with self.assertRaises(ValueError):
            select(read('development.csv') + read('confirmation.csv')[:1])

    def test_packet_conservation(self):
        obs, demand = observe(4, 'heavy', 24)
        traffic = arrivals(demand[H:])
        for m in METHODS:
            r = simulate(4, predict(obs[:-1],'heavy',m,load_model()), demand[H-1:-1],
                         actual(obs[H:]), traffic, .6)
            self.assertEqual(r['offered'],r['delivered']+r['pending']+r['dropped'])

    def test_full_grid(self):
        self.assertEqual(len(analyze()['means']), 8)
