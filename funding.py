"""Reproduce the 48 full funding hours of each December 2026 weekend.

Python 3.9+ with New York time zone data. No authentication or wallet.
Only aggregated rates and counts are printed. This is not a P/L calculator.
"""
import argparse
import csv
import datetime as dt
from decimal import Decimal
import json
from pathlib import Path
import sys
import time
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
HOUR = 3_600_000
TICKERS = ("AAPL", "AMZN", "GOOGL", "META", "MSFT", "NVDA", "TSLA")
DAYS = (4, 11, 18, 25)
API = "https://api.hyperliquid.xyz/info"


def request_for(ticker, day):
    start = dt.datetime(2026, 12, day, 20, tzinfo=NY)
    stop = dt.datetime(2026, 12, day + 2, 20, tzinfo=NY)
    assert (stop.timestamp() - start.timestamp()) * 1_000 == 48 * HOUR
    # Ask for an extra payment on either side to check the window.
    return {"type": "fundingHistory", "coin": "xyz:" + ticker,
            "startTime": int(start.timestamp()) * 1_000,
            "endTime": int(stop.timestamp()) * 1_000 + 2 * HOUR - 1}


def fetch(params):
    req = Request(API, data=json.dumps(params).encode("utf-8"),
                  headers={"Content-Type": "application/json",
                           "User-Agent": "FeelResearch/1.0 (+https://feel.cash)"})
    with urlopen(req, timeout=30) as res:
        return json.load(res)


def payments(params, data):
    if not isinstance(data, list):
        raise ValueError("Expected funding history")
    rates = {}
    for item in data:
        if item["coin"] != params["coin"]:
            raise ValueError("Unexpected contract")
        t = item["time"]
        if not (isinstance(t, int) and params["startTime"] <= t <= params["endTime"]):
            raise ValueError("Timestamp outside request")
        offset, delay = divmod(t - params["startTime"], HOUR)
        if delay >= 60_000 or offset in rates:
            raise ValueError("Late or repeated hourly timestamp")
        r = Decimal(item["fundingRate"])
        if not r.is_finite():
            raise ValueError("Invalid rate")
        rates[offset] = r
    # Hour labels 1..48 include Friday 21:00 through Sunday 20:00.
    if not all(i in rates for i in range(1, 49)):
        raise ValueError("Incomplete 48-hour window")
    return [rates[i] for i in range(1, 49)]


def sign(x):
    return int(x > 0) - int(x < 0)


def changes(s):
    return sum(a * b < 0 for a, b in zip(s, s[1:]))


def metrics(seq):
    if not seq:
        raise ValueError("Empty window")
    paid = sum(x > 0 for x in seq)
    received = sum(x < 0 for x in seq)
    nonzero = [sign(x) for x in seq if x]
    net = sum(seq)
    gross = sum(abs(x) for x in seq)
    return {
        "hours": len(seq),
        "long_pays": paid,
        "short_pays": received,
        "zero": len(seq) - paid - received,
        "both_sides_paid": int(paid > 0 and received > 0),
        "changes": changes([sign(x) for x in seq]),
        "changes_skip_zero": changes(nonzero),
        "net_bps_paid_by_long": format(net * 10_000, "f"),
        "gross_bps": format(gross * 10_000, "f"),
        "first_nonzero_sign": nonzero[0] if nonzero else 0,
        "net_sign": sign(net),
    }


def row(ticker, day, data):
    rates = payments(request_for(ticker, day), data)
    inner = metrics(rates[1:-1])
    return {"contract": "xyz:" + ticker, "friday_ny": "2026-12-%02d" % day,
            "christmas": int(day == 25), **metrics(rates),
            "inner_46_both_sides_paid": inner["both_sides_paid"],
            "inner_46_changes": inner["changes"],
            "inner_46_net_bps_paid_by_long": inner["net_bps_paid_by_long"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--public-api", action="store_true", help="Request 28 public windows")
    source.add_argument("--local", type=Path, help="Directory with TICKER-YYYYMMDD.json responses")
    args = parser.parse_args()
    rows = []
    for day in DAYS:
        for ticker in TICKERS:
            if args.public_api:
                if rows:
                    time.sleep(1)
                data = fetch(request_for(ticker, day))
            else:
                p = args.local / ("%s-202612%02d.json" % (ticker, day))
                data = json.loads(p.read_bytes())
            rows.append(row(ticker, day, data))
    out = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)


if __name__ == "__main__":
    main()
