"""Compare the weeks falling wholly between the two scheduled changes."""
import csv
from decimal import Decimal
from statistics import median

from collect import ROOT, require, store_table


def run():
    report = []
    for hours in (48, 46):
        with (ROOT / f"matched-{hours}h.csv").open(encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        counts = 0
        for period, low, high in (
            ("Before April 30", "2026-01-01", "2026-04-29"),
            ("Between changes", "2026-05-02", "2026-08-12"),
            ("After August 13", "2026-08-15", "2026-12-31"),
        ):
            selected = [r for r in rows if low <= r["friday_ny"] <= high]
            require(selected, f"No matched data for {period}")
            weeks = sorted({r["friday_ny"] for r in selected})
            diff = [Decimal(r["weekend_minus_weekday_gross_bps"]) for r in selected]
            counts += len(diff)
            report.append(dict(
                period=period, hours=hours, first_friday=weeks[0], last_friday=weeks[-1],
                fridays=len(weeks), pairs=len(diff),
                higher=sum(x > 0 for x in diff), equal=sum(x == 0 for x in diff),
                lower=sum(x < 0 for x in diff), median_difference_bps=median(diff),
            ))
        require(counts == sum(r["friday_ny"] not in ("2026-05-01", "2026-08-14")
                              for r in rows), "Unexpected window")
    store_table(ROOT / "timing-check.csv", report)


if __name__ == "__main__":
    run()
