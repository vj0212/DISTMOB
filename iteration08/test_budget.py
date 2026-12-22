"""Test the per-journey allowance and the archived paired results."""
import csv
import json
import unittest
import numpy as np
from budget import BUDGET, HERE, STEPS, USERS, HEADER, capped, summarize


class BudgetTest(unittest.TestCase):
    def test_balanced_and_paced(self):
        demand = np.ones((STEPS, USERS, 6))
        for t in range(STEPS):
            demand[t, np.arange(USERS), (np.arange(USERS) + t) % 6] = 0
        path = capped(demand, seed=1201, weight=0.)
        changes = (path[1:] != path[:-1]).sum(axis=1)
        quota = changes[0] + (BUDGET - changes[0]) * np.arange(STEPS) // (STEPS - 1)
        self.assertTrue(np.all(changes.cumsum() <= quota))
        self.assertTrue(np.all(np.sort(path[1:], axis=1) == np.repeat(np.arange(6), 4)))
        self.assertGreater(changes[1:].sum(), 0)
        self.assertEqual(BUDGET, 115)

    def test_infeasible_and_invalid(self):
        frame = np.zeros((STEPS, USERS, 6))
        with self.assertRaisesRegex(ValueError, "Initial"):
            capped(frame, 1201, 0., budget=0)
        frame[0, 0, 0] = np.nan
        with self.assertRaises(ValueError):
            capped(frame, 1201, 0.)

    def test_saved_results(self):
        with (HERE / "journeys.csv").open(newline="") as f:
            reader = csv.reader(f)
            self.assertEqual(next(reader), list(HEADER))
            rows = list(reader)
        self.assertEqual(len(rows), 280)
        self.assertEqual(summarize(rows), json.loads((HERE / "summary.json").read_text()))
        with self.assertRaises(ValueError):
            summarize(rows[:-1])
        with self.assertRaises(ValueError):
            summarize(rows + [rows[0]])
        sample = next(row for row in rows if row[3] == "capped")
        sample[4] = str(BUDGET + 1)
        sample[10] = str((BUDGET + 1) / (STEPS * USERS))
        with self.assertRaises(ValueError):
            summarize(rows)


if __name__ == "__main__":
    unittest.main()
