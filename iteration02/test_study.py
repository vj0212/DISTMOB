import unittest
import numpy as np

from control import QUOTAS, assign, greedy, hysteresis, measure
from network import Frame, USERS, APS, full_rate, journey, service
from experiment import DEV, TEST, MARGINS, WEIGHTS, select
from analysis import interval


class Study(unittest.TestCase):
    def test_weak_link_and_airtime(self):
        rate = full_rate(np.array([-1000., 0., 1000.]))
        np.testing.assert_allclose(rate, [0, 8, 24], atol=1e-12)
        f = Frame(np.zeros((24, 6)), None, None, None)
        np.testing.assert_allclose(service(f, USERS % 6), 2.)
        self.assertAlmostEqual(service(f, USERS*0).sum(), 8.)

    def test_replay_is_causal(self):
        for a, b in zip(journey(11, 5), journey(11, 12)):
            for attr in vars(a):
                np.testing.assert_array_equal(getattr(a, attr), getattr(b, attr))

    def test_equal_links(self):
        signal = np.zeros((24, 6))
        np.testing.assert_array_equal(greedy(signal), USERS % 6)
        np.testing.assert_array_equal(hysteresis(signal, USERS % 6, 0), USERS % 6)

    def test_quota_space_and_capacity(self):
        self.assertEqual(len(np.unique(QUOTAS, axis=0)), 31)
        self.assertTrue(np.all(QUOTAS.sum(1) == 24))
        for frame in journey(99, 6):
            for flexible in [True, False]:
                plan = assign(frame, USERS % 6, .1, flexible)
                counts = np.bincount(plan, minlength=6)
                options = QUOTAS if flexible else QUOTAS[:1]
                self.assertTrue(np.any((options == counts).all(1)))
                self.assertTrue(np.all(np.bincount(plan, service(frame, plan)) <= 24+1e-10))

    def test_one_slot_move_can_help(self):
        # All devices have ample service. A 3/5/4/4/4/4 plan can avoid a move.
        f = Frame(None, np.ones(24), np.full((24, 6), 24.), np.zeros((24, 6)))
        old = USERS % 6
        old[0] = 1
        self.assertEqual(np.sum(assign(f, old, .1) != old), 1)
        np.testing.assert_array_equal(assign(f, old, .1, True), old)

    def test_constant_ap_cost_cancels_for_fixed_counts(self):
        f = next(journey(101))
        alt = Frame(f.signal, f.demand, f.predicted, f.penalty + APS)
        np.testing.assert_array_equal(assign(f, USERS % 6, .1), assign(alt, USERS % 6, .1))

    def test_selection_and_split(self):
        self.assertFalse(set(DEV) & set(TEST))
        rows = [dict(seed=s, policy=p, value=v, switch=.03 if v == 0 else .01,
                     outage=v) for s in DEV for p, grid in
                [('fixed', WEIGHTS), ('hysteresis', MARGINS)] for v in grid]
        self.assertEqual(select(rows), (.025, 1.8))
        with self.assertRaises(ValueError):
            select(rows + [dict(seed=101)])

    def test_interval_and_initial_switch(self):
        self.assertEqual(interval(np.ones(30)), [1., 1., 1.])
        r = measure(11, journey(11, 1), 'hysteresis', 1e6)
        self.assertEqual(r['switch'], 0)
