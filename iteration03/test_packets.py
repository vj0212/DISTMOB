import csv
import unittest
from pathlib import Path

import numpy as np

from network import advance, journey, service, full_rate, USERS
from packets import arrivals, fifo, delays
from study import schedule, decisions, cochannel


class Tests(unittest.TestCase):
    def test_fractional_arrivals(self):
        a = arrivals(np.ones((3, 2)))
        np.testing.assert_array_equal(a.sum(0), [25, 25])

    def test_partial_and_pause(self):
        a, b, lost, pending = fifo(np.array([[2], [1], [0], [0]]),
                                   np.array([[6000], [0], [6000], [12000]]), limit=2)
        np.testing.assert_array_equal(b[:, 0], [0, 0, 1, 1])
        self.assertEqual((lost[0], pending[0]), (1, 0))
        self.assertEqual(delays(a, b), (35, 39.5, 10))

    def test_no_banking_idle_capacity(self):
        _, b, lost, pending = fifo(np.array([[0], [1]]), np.array([[24000], [0]]))
        self.assertEqual((b.sum(), lost.sum(), pending.sum()), (0, 0, 1))

    def test_separate_jitter_streams(self):
        a = np.array([[1, 1], [0, 0]])
        self.assertTrue(np.isnan(delays(a, np.eye(2, dtype=int))[2]))

    def test_pauses(self):
        rates = np.array([[3., 3.]])
        for pause in (0, 20, 50, 100):
            bits = schedule(rates, np.array([[True, False]]), pause)
            np.testing.assert_array_equal(bits.sum(0), [3000*(100-pause), 300000])
        with self.assertRaises(ValueError):
            schedule(rates, rates > 0, 15)

    def test_wall_direction(self):
        x, v = advance(np.array([119., 2., 5., 119.]), np.array([2., -2., -7., 1.]))
        np.testing.assert_array_equal(x, [119, 0, 2, 120])
        np.testing.assert_array_equal(v, [-2, 2, 7, -1])
        np.testing.assert_array_equal(advance(x, v)[0], [117, 2, 9, 119])

    def test_interference_and_zero_pause(self):
        frame = next(journey(55))
        plan = USERS % 6
        rate = service(frame, plan)
        stress = cochannel(frame, plan)
        self.assertTrue((stress <= rate).all() and (stress < rate).any())
        bits = schedule(rate[None], np.ones((1, 24), bool), 0)
        np.testing.assert_allclose(bits.sum(0)/100000, rate, atol=.0001)

    def test_random_fifo_against_packet_loop(self):
        rng = np.random.default_rng(13)
        x = rng.integers(0, 8, (100, 3))
        cap = rng.integers(0, 75000, x.shape)
        a, b, lost, pending = fifo(x, cap, limit=5)
        for j in range(3):
            queue = []
            for t, incoming in enumerate(x[:, j]):
                count = min(incoming, 5-len(queue))
                queue.extend([12000]*count)
                budget = cap[t, j]
                finished = 0
                while queue and budget >= queue[0]:
                    budget -= queue.pop(0)
                    finished += 1
                if queue:
                    queue[0] -= budget
                self.assertEqual((a[t,j], b[t,j]), (count, finished))
            self.assertEqual(len(queue), pending[j])

    def test_old_motion_reference(self):
        path = Path(__file__).resolve().parents[1]/'iteration02/results/confirmation.csv'
        with path.open() as f:
            row = next(r for r in csv.DictReader(f) if r['seed']=='101'
                       and r['policy']=='fixed' and float(r['value']) == .1)
        frames = list(journey(101, reflect=False))
        p = decisions(101, frames, 'fixed-0.10')
        outage = np.mean([service(f, plan) < f.demand for f, plan in zip(frames, p[1:])])
        self.assertAlmostEqual(outage, float(row['outage']))
        self.assertAlmostEqual(np.mean(p[1:] != p[:-1]), float(row['switch']))
