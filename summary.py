"""Read the published aggregates and optionally check a second CSV against them."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path
from statistics import median

from funding import DAYS, TICKERS

SAMPLE = Path(__file__).with_name("feel-equity-perps-weekend-funding-2026-12.csv")


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        items = list(csv.DictReader(src))
    rows = {}
    for item in items:
        key = (item.pop("friday_ny"), item.pop("contract"))
        if key in rows:
            raise ValueError(f"Duplicate row for {key}")
        r = rows[key] = {k: Decimal(v) for k, v in item.items()}
        if (r["hours"] != 48 or r["long_pays"] + r["short_pays"] + r["zero"] != 48
                or r["christmas"] != int(key[0] == "2026-12-25")
                or r["gross_bps"] < abs(r["net_bps_paid_by_long"])):
            raise ValueError(f"Inconsistent row for {key}")
    expected = {(f"2026-12-{day:02d}", "xyz:" + symbol) for day in DAYS for symbol in TICKERS}
    if set(rows) != expected:
        raise ValueError(f"Unexpected or missing contract-weekends in {path}")
    return rows


def summarize(label, rows):
    def total(column):
        return sum(r[column] for r in rows)

    net = [r["net_bps_paid_by_long"] for r in rows]
    changes = [r["changes"] for r in rows]
    print(f"{label} | {len(rows)} cases, {total('hours')} hours")
    print(f"  Long paid {total('long_pays')}, short paid {total('short_pays')}, zero {total('zero')}")
    print(f"  Both sides paid in {total('both_sides_paid')} cases")
    print(f"  Changes {sum(changes)}/{47 * len(rows)}, median {median(changes)},"
          f" range {min(changes)} to {max(changes)}")
    if all(r["zero"] == 0 for r in rows):
        print(f"  Same first and last side in {sum(c % 2 == 0 for c in changes)} cases")
    print(f"  Long paid net in {sum(v > 0 for v in net)} cases, median {median(net):.6f} bp")
    print("  First nonzero rate and net have opposite signs in",
          sum(r["first_nonzero_sign"] * r["net_sign"] < 0 for r in rows), "cases")
    print(f"  Inner 46 hours with both sides paying in {total('inner_46_both_sides_paid')} cases,"
          f" {total('inner_46_changes')} changes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comparison", nargs="?", type=Path)
    args = parser.parse_args()
    base = load(SAMPLE)
    rows = load(args.comparison) if args.comparison else base
    for date in sorted({k[0] for k in rows}):
        summarize(date, [row for key, row in rows.items() if key[0] == date])
    summarize("First three weekends", [r for r in rows.values() if not r["christmas"]])
    example = rows["2026-12-18", "xyz:NVDA"]
    net, gross = example["net_bps_paid_by_long"], example["gross_bps"]
    print(f"Dec 18 NVDA long per $1,000: paid ${(gross + net) / 20:.7f},"
          f" received ${(gross - net) / 20:.7f}, cash flow ${-net / 10:.7f}")
    if args.comparison:
        changed = [key for key, r in rows.items() if r != base[key]]
        if changed:
            raise SystemExit(f"Rows that differ from the publication: {changed}")
        print("All 28 rows match the publication.")


if __name__ == "__main__":
    main()
