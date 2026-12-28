import json
import unittest
from datetime import date, datetime
from decimal import Decimal as D

from analyze import compare, describe, metrics, pair
from collect import H, UTC, calendar_rows, candidates, groups, hours, params, validate

F = date.fromisoformat("2026-12-18")
B = D("0.0001")


class MatchedTest(unittest.TestCase):
    def test_calendar(self):
        rows = list(calendar_rows())
        self.assertEqual(len(rows), 52)
        self.assertEqual(len(candidates()), 40)
        self.assertEqual([str(r["friday_ny"]) for r in rows if r["excluded"] == "holiday"],
                         ["2026-" + mmdd for mmdd in ("01-02", "01-16", "02-13", "04-03", "05-22",
                                                        "06-19", "07-03", "09-04", "11-27", "12-25")])
        self.assertEqual([r["weekend_hours"] for r in rows if r["excluded"] == "clock_change"],
                         [47, 49])
        self.assertEqual(candidates()[-3:], [date(2026, 12, day) for day in (4, 11, 18)])

    def test_intervals(self):
        def bounds(d):
            seq = hours(d)
            return [datetime.fromtimestamp(seq[i] * 3600, UTC).strftime("%m-%d %H")
                    for i in (0, -1)]

        self.assertEqual(bounds(F), ["12-19 02", "12-21 01"])
        self.assertEqual(bounds(date(2026, 12, 15)), ["12-16 02", "12-18 01"])
        self.assertEqual(bounds(date(2026, 6, 12)), ["06-13 01", "06-15 00"])

    def test_payloads(self):
        requests = [params("AAPL", g) for g in groups(candidates())]
        self.assertEqual(len(requests), 15)
        self.assertEqual(requests[0]["coin"], "xyz:AAPL")
        self.assertTrue(all(0 < q["endTime"] - q["startTime"] < 500 * H for q in requests))
        self.assertTrue(all(a["endTime"] < b["startTime"] for a, b in zip(requests, requests[1:])))

    def test_validate(self):
        q = params("AMZN", [F])
        t = q["startTime"]
        item = {"coin": "xyz:AMZN", "fundingRate": "0.00010", "time": t}
        self.assertEqual(validate(q, json.dumps([item])), {t // H: B})
        self.assertEqual(validate(q, "[]"), {})
        for changes in (dict(coin="xyz:NVDA"), dict(time=t - H), dict(time=t + 60_000),
                        dict(time=q["endTime"] + 1), dict(fundingRate="NaN"), dict(fundingRate=1)):
            with self.assertRaises(ValueError):
                validate(q, json.dumps([{**item, **changes}]))
        for items in ([item, item], [dict(item, time=t + H), item]):
            with self.assertRaises(ValueError):
                validate(q, json.dumps(items))

    def test_sign_vs_size(self):
        row = metrics([B, -4 * B, 2 * B] + [D(0)] * 45)
        self.assertEqual((row["gross_bps"], row["net_bps_paid_by_long"]), (7, -1))
        self.assertEqual((row["long_pays"], row["short_pays"], row["zero"]), (2, 1, 45))
        self.assertEqual(row["more_often_received_net"], 1)
        self.assertEqual(row["changes"], 2)

    def test_zero_interrupts_switches(self):
        row = metrics([B, D(0), -B] * 16)
        self.assertEqual(row["changes"], 15)
        self.assertEqual(row["net_bps_paid_by_long"], 0)
        self.assertEqual(row["both_sides_paid"], 1)
        self.assertEqual(row["more_often_received_net"], 0)
        self.assertEqual(metrics([D(0)] * 46)["both_sides_paid"], 0)

    def test_endpoints(self):
        data = dict.fromkeys(hours(date(2026, 12, 15)), -B)
        data.update(dict.fromkeys(hours(F), B))
        data[hours(F)[-1]] = 5 * B
        data[hours(F)[0]] = -3 * B
        self.assertEqual(pair("META", F, data)["weekend_minus_weekday_gross_bps"], 6)
        self.assertEqual(pair("META", F, data, 1)["weekend_minus_weekday_gross_bps"], 0)
        self.assertEqual(pair("META", F, data)["weekday_net_bps_paid_by_long"], -48)
        del data[hours(F)[8]]
        with self.assertRaises(KeyError):
            pair("META", F, data)

    def test_matched_comparison(self):
        self.assertEqual(compare([-2, 0, 0, 3, 10, 4]),
                         dict(n=6, higher=3, equal=2, lower=1, median=1.5))
        data = dict.fromkeys(hours(date(2026, 12, 15)), B)
        data.update(dict.fromkeys(hours(F), B))
        row = pair("META", F, data)
        self.assertNotIn("per_friday", describe([row]))
        rows = [dict(row, contract="xyz:" + t) for t in
                ("AAPL", "AMZN", "GOOGL", "META", "MSFT", "NVDA", "TSLA")]
        self.assertEqual(describe(rows)["per_friday"]["equal"], 1)
        with self.assertRaises(ValueError):
            describe(rows + rows)


if __name__ == "__main__":
    unittest.main()
