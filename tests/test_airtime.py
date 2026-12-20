"""Run with python -m unittest discover -s tests -p test_airtime.py."""
import unittest

import numpy as np

from distmob import DistMobSim, POLICY_NAMES, SimConfig, generate_trace


def network(users=1, model="equal_airtime"):
    return DistMobSim(SimConfig(n_users=users, n_aps=2, service_model=model))


class AirtimeTest(unittest.TestCase):
    def test_legacy_reproduction_and_link_degradation(self):
        self.assertEqual(SimConfig().service_model, "legacy")
        with self.assertRaises(ValueError):
            network(model="typo")
        for model in ("legacy", "equal_airtime"):
            sim = network(model=model)
            values = []
            for loss in (0, 20, 40):
                sim.disturbance[:] = loss
                rate, outage, _, _ = sim.evaluate_assignments([0], np.array([3.0]))
                values.append(rate[0])
                self.assertEqual(outage[0], rate[0] < 3)
            if model == "legacy":
                np.testing.assert_allclose(values, [24, 24, 24])
            else:
                self.assertGreater(values[0], values[1])
                self.assertGreater(values[1], values[2])
                self.assertLess(values[2], 0.02)

    def test_hand_calculated_rates_and_unused_ap(self):
        sim = network(2)
        sim.link_score = lambda: np.array([[0., 0.], [30., 30.]])
        rate, outage, _, counts = sim.evaluate_assignments([0, 0], np.array([4., 13.]))
        np.testing.assert_allclose(rate, [4, 12])
        np.testing.assert_array_equal(outage, [False, True])
        np.testing.assert_array_equal(counts, [2, 0])

    def test_planner_uses_its_own_scale(self):
        sim = network()
        self.assertAlmostEqual(sim._planner_rate_from_snr(0., 2), 3.8)
        self.assertAlmostEqual(sim._rate_from_snr(0., 2), 4.)

    def test_arrival_and_extreme_signal(self):
        sim = network(2)
        sim.link_score = lambda: np.array([[1e5, -1e5], [1e5, 10.]])
        np.testing.assert_array_equal(sim.choose_assoc("load_aware", np.ones(2)), [0, 1])
        np.testing.assert_allclose(sim._rate_from_snr(np.array([-1e5, 1e5]), 1), [0, 24])

    def test_ap_and_link_limits_across_controllers(self):
        cfg = SimConfig(n_users=8, n_aps=3, steps=12, service_model="equal_airtime")
        trace = generate_trace(cfg, seed=81, steps=cfg.steps)
        for policy in POLICY_NAMES + ["stable_global_oracle", "stable_global_no_switch"]:
            with self.subTest(policy=policy):
                sim = DistMobSim(cfg, trace_data=trace)
                metrics = sim.run(policy, steps=cfg.steps)
                for t, (assoc, rate) in enumerate(zip(metrics["user_assoc"], metrics["user_thr"])):
                    sim._load_trace_step(t)
                    limit = sim._rate_from_snr(sim.link_score()[np.arange(cfg.n_users), assoc], 1)
                    self.assertTrue(np.all((rate >= 0) & (rate <= limit + 1e-10)))
                    totals = np.bincount(assoc, weights=rate, minlength=cfg.n_aps)
                    self.assertTrue(np.all(totals <= cfg.capacity_per_ap + 1e-10))
