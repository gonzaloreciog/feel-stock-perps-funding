"""Summarize previously downloaded rates without network access."""
import json
from statistics import median

from collect import DAYS, ROOT, TICKERS, candidates, groups, hours, load, require, store_table


def sign(x):
    return int(x > 0) - int(x < 0)


def metrics(rates):
    require(len(rates) in (46, 48), "Invalid window")
    pos = sum(r > 0 for r in rates)
    neg = sum(r < 0 for r in rates)
    net = sum(rates) * 10000
    gross = sum(abs(r) for r in rates) * 10000
    return dict(long_pays=pos, short_pays=neg, zero=len(rates) - pos - neg,
                both_sides_paid=int(pos > 0 and neg > 0),
                changes=sum(a * b < 0 for a, b in zip(rates, rates[1:])),
                net_bps_paid_by_long=net, gross_bps=gross,
                more_often_received_net=int(sign(pos - neg) * sign(net) == -1))


def pair(ticker, fri, data, trim=0):
    require(trim in (0, 1), "Unknown sensitivity window")
    result = dict(contract="xyz:" + ticker, friday_ny=str(fri), hours=48 - 2 * trim)
    gross = []
    for key, offset in (("weekday", -3), ("weekend", 0)):
        timestamps = list(hours(fri + offset * DAYS))
        require(len(timestamps) == 48, "Unmatched calendar window")
        subset = [data[h] for h in timestamps[trim:48 - trim]]
        values = metrics(subset)
        gross.append(values["gross_bps"])
        result.update({key + "_" + field: v for field, v in values.items()})
    result["weekend_minus_weekday_gross_bps"] = gross[1] - gross[0]
    return result


def compare(values):
    require(values, "No comparisons")
    return dict(n=len(values), higher=sum(x > 0 for x in values),
                lower=sum(x < 0 for x in values), equal=sum(x == 0 for x in values),
                median=median(values))


def describe(rows):
    if not rows:
        return None
    diff = "weekend_minus_weekday_gross_bps"
    by_week = {}
    for r in rows:
        by_week.setdefault(r["friday_ny"], {})[r["contract"]] = r[diff]
    full = sorted(k for k in by_week if len(by_week[k]) == len(TICKERS))
    require(sum(len(d) for d in by_week.values()) == len(rows), "Duplicate pair")
    result = dict(paired_gross=compare([r[diff] for r in rows]),
                  distinct_fridays=len(by_week), full_fridays=len(full))
    if full:
        result["all_seven_pairs"] = compare([r[diff] for r in rows if r["friday_ny"] in full])
        result["per_friday"] = compare([median(by_week[k].values()) for k in full])
    for key in ("weekday", "weekend"):
        def values(name):
            return [r[key + "_" + name] for r in rows]
        result[key] = dict(
            net_paid_by_long=compare(values("net_bps_paid_by_long")),
            median_gross_bps=median(values("gross_bps")),
            median_changes=median(values("changes")),
            total_changes=sum(values("changes")),
            both_sides_paid=sum(values("both_sides_paid")),
            more_often_received_net=sum(values("more_often_received_net")),
            hours_long_paid=sum(values("long_pays")),
            hours_short_paid=sum(values("short_pays")), hours_zero=sum(values("zero")),
        )
    return result


def splits(rows):
    before = [r for r in rows if r["friday_ny"] < "2026-12-01"]
    dec = [r for r in rows if r["friday_ny"] >= "2026-12-01"]
    result = {"jan_nov": describe(before), "dec": describe(dec), "all": describe(rows)}
    for cohort, pool in (("jan_nov", before), ("year", rows)):
        result[cohort + "_by_ticker"] = {
            t: describe([r for r in pool if r["contract"] == "xyz:" + t]) for t in TICKERS}
        result[cohort + "_by_quarter"] = {
            "Q" + str(q): describe([r for r in pool
                if (int(r["friday_ny"][5:7]) - 1) // 3 + 1 == q]) for q in range(1, 5)}
    return result


def run():
    full_rows, inner_rows, coverage = [], [], []
    for selection in groups(candidates()):
        for ticker in TICKERS:
            data = load(ticker, selection)
            for fri in selection:
                absent = [[h for h in hours(fri + d * DAYS) if h not in data] for d in (-3, 0)]
                coverage.append(dict(contract="xyz:" + ticker, friday_ny=str(fri),
                                     weekday_missing=len(absent[0]), weekend_missing=len(absent[1]),
                                     complete=int(not any(absent))))
                if not any(absent):
                    full_rows.append(pair(ticker, fri, data))
                    inner_rows.append(pair(ticker, fri, data, trim=1))
    require(len(coverage) == 280, "Unexpected calendar")
    require(len(full_rows) == len(inner_rows) == sum(r["complete"] for r in coverage), "Missing pair")

    def key(r):
        return r["friday_ny"], r["contract"]

    store_table(ROOT / "coverage-2026.csv", sorted(coverage, key=key))
    for label, rows in (("48h", full_rows), ("46h", inner_rows)):
        rows.sort(key=key)
        store_table(ROOT / ("matched-" + label + ".csv"), rows)
        summary = splits(rows)
        report = json.dumps(summary, default=str, sort_keys=True, indent=2)
        (ROOT / ("summary-" + label + ".json")).write_text(report + "\n", encoding="utf-8")
        print(label, len(rows), "pairs", len(coverage) - len(rows), "incomplete")
        print(label, "Jan-Nov", summary["jan_nov"]["paired_gross"])
        print(label, "2026", summary["all"]["paired_gross"])


if __name__ == "__main__":
    run()
