"""Small, offline checks. The public data assertions use the accompanying CSV."""
import csv
from decimal import Decimal
from pathlib import Path
import unittest

from funding import HOUR, metrics, payments, request_for, row


class FundingTests(unittest.TestCase):
    def setUp(self):
        self.params = request_for("NVDA", 18)
        self.data = [
            {"time": self.params["startTime"] + i * HOUR + 23,
             "coin": "xyz:NVDA", "fundingRate": "0.0001"}
            for i in range(50)
        ]

    def test_bounds_and_sort_order(self):
        self.data[0]["fundingRate"] = self.data[-1]["fundingRate"] = "-0.05"
        self.data[1]["fundingRate"] = "-0.0003"
        self.data[-2]["fundingRate"] = "-0.0002"
        result = row("NVDA", 18, self.data[::-1])
        self.assertEqual((result["hours"], result["long_pays"], result["short_pays"]), (48, 46, 2))
        self.assertEqual(result["changes"], 2)
        self.assertEqual(result["first_nonzero_sign"], -1)
        self.assertEqual(result["net_sign"], 1)
        self.assertEqual(Decimal(result["net_bps_paid_by_long"]), 41)
        self.assertEqual(Decimal(result["gross_bps"]), 51)
        self.assertEqual(result["inner_46_changes"], 0)
        self.assertEqual(result["inner_46_both_sides_paid"], 0)
        self.assertEqual(Decimal(result["inner_46_net_bps_paid_by_long"]), 46)

    def test_zero_rate_never_counts_as_a_change_of_side(self):
        r = metrics([Decimal(t) for t in (0, 1, 0, -1, 0)])
        self.assertEqual((r["changes"], r["changes_skip_zero"]), (0, 1))
        self.assertEqual((r["both_sides_paid"], r["net_sign"], r["zero"]), (1, 0, 3))
        self.assertEqual(metrics([Decimal(0)])["first_nonzero_sign"], 0)

    def test_either_side_can_have_the_larger_payments(self):
        r = metrics(list(map(Decimal, ("0.0002", "0.0001", "-0.0004"))))
        self.assertEqual((r["long_pays"], r["short_pays"]), (2, 1))
        self.assertEqual(Decimal(r["net_bps_paid_by_long"]), -1)
        self.assertEqual(Decimal(r["gross_bps"]), 7)

    def test_incomplete_or_duplicate_hours(self):
        for sample in [self.data[:7] + self.data[8:], self.data + [self.data[8]]]:
            with self.assertRaises(ValueError):
                payments(self.params, sample)

    def test_contract_time_and_numeric_checks(self):
        for change in ({"coin": "xyz:TSLA"}, {"time": self.params["startTime"] - 1},
                       {"time": self.params["startTime"] + HOUR + 60_000},
                       {"fundingRate": "NaN"}, {"fundingRate": "Infinity"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                payments(self.params, self.data[:1] + [{**self.data[1], **change}] + self.data[2:])

    def test_frozen_sample(self):
        path = Path(__file__).with_name("feel-equity-perps-weekend-funding-2026-12.csv")
        with path.open(encoding="utf-8", newline="") as src:
            rows = list(csv.DictReader(src))
        self.assertEqual(len({(r["contract"], r["friday_ny"]) for r in rows}), 28)
        self.assertEqual(len(rows), 28)
        for group, n, flips, positives, longs_owe in [("0", 21, 283, 773, 20), ("1", 7, 36, 307, 7)]:
            selected = [r for r in rows if r["christmas"] == group]
            self.assertEqual(len(selected), n)
            self.assertTrue(all(int(r["hours"]) == 48 and int(r["zero"]) == 0 for r in selected))
            self.assertTrue(all(r["both_sides_paid"] == r["inner_46_both_sides_paid"] == "1"
                                for r in selected))
            self.assertEqual(sum(int(r["changes"]) for r in selected), flips)
            self.assertEqual(sum(int(r["long_pays"]) for r in selected), positives)
            self.assertEqual(sum(Decimal(r["net_bps_paid_by_long"]) > 0 for r in selected), longs_owe)


if __name__ == "__main__":
    unittest.main()
