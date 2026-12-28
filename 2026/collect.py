"""Read public hourly funding records. Python 3.9+ with IANA tzdata."""
import csv
import hashlib
import json
import time
import urllib.request
from datetime import date, datetime, time as wall, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
UTC = timezone.utc
DAYS = timedelta(days=1)
H = 3_600_000
TICKERS = ("AAPL", "AMZN", "GOOGL", "META", "MSFT", "NVDA", "TSLA")
INFO = "https://api.hyperliquid.xyz/info"
# Full and partial NASDAQ closures, checked against NYSE's 2026 calendar.
CLOSED = frozenset(date(2026, m, d) for m, d in (
    (1, 1), (1, 19), (2, 16), (4, 3), (5, 25), (6, 19), (7, 3),
    (9, 7), (11, 26), (11, 27), (12, 24), (12, 25),
))
ROOT = Path(__file__).resolve().parent
RAW = ROOT / "cache"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def iso_now():
    return datetime.now(UTC).isoformat()


def batch_hours(d):
    """Integer UTC hour of the local 8 p.m. boundary."""
    stamp = datetime.combine(d, wall(20), tzinfo=ET).timestamp()
    require(stamp % 3600 == 0, "Whole hours only")
    return int(stamp // 3600)


def hours(first_day):
    return range(batch_hours(first_day) + 1, batch_hours(first_day + 2 * DAYS) + 1)


def calendar_rows():
    fri = date(2026, 1, 2)
    while fri.year == 2026:
        tues = fri - 3 * DAYS
        omit = [str(d) for d in sorted(CLOSED) if tues <= d <= fri + 3 * DAYS]
        wd, we = hours(tues), hours(fri)
        reason = "holiday" if omit else "clock_change" if len(wd) != 48 or len(we) != 48 else ""
        yield dict(friday_ny=fri, weekday_start=tues, weekday_hours=len(wd),
                   weekend_hours=len(we), excluded=reason, holiday_dates="|".join(omit))
        fri += 7 * DAYS


def candidates():
    return [r["friday_ny"] for r in calendar_rows() if not r["excluded"]]


def groups(fridays):
    """Up to three calendar weeks per request, below the 500-element cap."""
    active = []
    for fri in fridays:
        if active and fri - active[0] > 14 * DAYS:
            yield active
            active = []
        active.append(fri)
    if active:
        yield active


def params(ticker, group):
    require(ticker in TICKERS and group, "Bad query")
    start = batch_hours(group[0] - 3 * DAYS)
    stop = batch_hours(group[-1] + 2 * DAYS) + 2
    require(0 < stop - start < 500, "Too many hours")
    return {"type": "fundingHistory", "coin": "xyz:" + ticker,
            "startTime": start * H, "endTime": stop * H - 1}


def validate(q, body):
    rows = json.loads(body)
    require(isinstance(rows, list) and len(rows) < 500, "Expected a bounded list")
    result = {}
    prev = -1
    for row in rows:
        t = row["time"]
        require(type(t) is int and q["startTime"] <= t <= q["endTime"], "Timestamp outside query")
        require(row["coin"] == q["coin"], "Wrong contract")
        h, ms = divmod(t, H)
        require(ms < 60_000 and h > prev, "Late, duplicate or unordered hourly record")
        require(isinstance(row["fundingRate"], str), "Expecting a decimal string")
        value = Decimal(row["fundingRate"])
        require(value.is_finite(), "Nonfinite rate")
        result[h] = value
        prev = h
    return result


def filename(ticker, group):
    return RAW / (ticker + "_" + str(group[0]) + "_" + str(group[-1]) + ".json")


class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def load(ticker, group, download=False):
    path = filename(ticker, group)
    query = params(ticker, group)
    if not path.exists():
        require(download, "Missing " + path.name + ". Download the data first.")
        RAW.mkdir(mode=0o700, exist_ok=True)
        requested = iso_now()
        req = urllib.request.Request(
            INFO, data=json.dumps(query).encode(),
            headers={"Content-Type": "application/json", "User-Agent": "FeelResearch/1.0"},
        )
        with urllib.request.build_opener(Direct()).open(req, timeout=40) as res:
            require(res.status == 200 and res.geturl() == INFO, "Unexpected response")
            body = res.read(2_000_000)
        rates = validate(query, body)
        record = dict(started=requested, finished=iso_now(), source=INFO, request=query,
                      name=path.name, rows=len(rates), sha256=hashlib.sha256(body).hexdigest())
        with path.open("xb") as f:
            f.write(body)
        with (RAW / "sources.jsonl").open("a", encoding="utf-8") as f:
            print(json.dumps(record), file=f)
        return rates
    records = [json.loads(row) for row in (RAW / "sources.jsonl").read_text().splitlines()]
    observation, = (r for r in records if r["name"] == path.name)
    body = path.read_bytes()
    require(observation["request"] == query and observation["source"] == INFO, "Wrong request")
    require(hashlib.sha256(body).hexdigest() == observation["sha256"], "Stored file changed")
    result = validate(query, body)
    require(len(result) == observation["rows"], "Incorrect coverage")
    return result


def store_table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(sample=False):
    grid = list(calendar_rows())
    usable = candidates()
    require(len(grid) == 52 and len(usable) == 40, "Unexpected calendar")
    store_table(ROOT / "calendar-2026.csv", grid)
    calls = [(t, g) for g in groups(usable) for t in TICKERS]
    print(len(grid), "Fridays,", len(usable), "matched dates,", len(calls), "requests")
    if sample:
        calls = [calls[0], calls[-2]]
    last_end = None
    for i, (t, g) in enumerate(calls):
        exists = filename(t, g).exists()
        if not exists and last_end is not None:
            time.sleep(max(0, 15 - (time.monotonic() - last_end)))
        data = load(t, g, download=True)
        if not exists:
            last_end = time.monotonic()
        print(i + 1, t, g[0], g[-1], len(data), "cached" if exists else "downloaded", flush=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true", help="Check just two requests")
    options = parser.parse_args()
    run(options.sample)
