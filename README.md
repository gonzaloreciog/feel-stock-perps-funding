# Who pays funding on stock perps over a weekend?

> **[Weekend and midweek funding across 40 weeks in 2026](2026/README.md)** · Compare 280 pairs from seven stock perps, including the 21 weekend observations below. The December study and its original files remain available [as first published](https://github.com/gonzaloreciog/feel-stock-perps-funding/tree/v2026.12).

**Feel.cash · December 28, 2026 · Seven equity perpetuals on Hyperliquid**

The side paying funding switched at least once in **all 21 contract-weekends** we checked. For 18 of them, someone looking only at the first and last payments would have seen the same side pay both times.

A positive hourly funding rate means longs pay shorts. A negative rate means shorts pay longs. **The size of each rate matters as much as the direction.**

## Nvidia on December 18–20

For the `xyz:NVDA` perpetual, longs paid in 27 of the 48 hours and received in 21. The paying side changed 18 times. Even though longs paid more often, they **received more in total** on a constant $1,000 exposure.

| From the long side | Hours | Sum of rate magnitudes | Amount on $1,000 held constant |
| --- | ---: | ---: | ---: |
| Paid to shorts | 27 | 6.160946 bp | $0.6160946 |
| Received from shorts | 21 | 8.596931 bp | $0.8596931 |
| **Net received** | | **2.435985 bp** | **$0.2435985** |

This was the only one of the 21 cases where longs received net funding on that basis. A position with a fixed quantity can have a different result because its dollar value changes at each payment. These amounts exclude trading fees, price changes, slippage and liquidation.

[See how funding and trading fees work on Feel.cash](https://docs.feel.cash/perps/fees-and-funding#funding) · [Compare a tokenized stock and a stock perp](https://docs.feel.cash/perps/perps#buy-vs-perps)

## What we measured

The seven contracts are the trade[XYZ] equity perpetuals for Apple, Amazon, Alphabet, Meta, Microsoft, Nvidia and Tesla. We fixed the company group, time windows and measures before retrieving the historical rates. We had already seen current market data. The sample covers one operator, seven large companies and three adjacent weekends, with a separate holiday comparison.

| December 2026 in New York | Cases with both payers | Hours longs paid / shorts paid | Changes of payer | Median changes per case | Cases with net cost to longs | Median net cost to longs in bp |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4–6 | 7 of 7 | 237 / 99 | 114 | 16 | 7 | 3.205368 |
| 11–13 | 7 of 7 | 275 / 61 | 74 | 10 | 7 | 1.895664 |
| 18–20 | 7 of 7 | 261 / 75 | 95 | 12 | 6 | 1.645686 |
| **Three weekends** | **21 of 21** | **773 / 235** | **283** | **13** | **20** | **2.065771** |
| Christmas, 25–27, separate | 7 of 7 | 307 / 29 | 36 | 6 | 7 | 2.382158 |

One case is one contract in one 48-hour window. Each has 47 adjacent pairs of payments. There were 283 changes across 987 possible transitions in the first three weekends, ranging from 8 to 20 changes per case. The first nonzero payment and the net rate had opposite signs six times, all on December 4–6. Removing the first and last payments left **both payers in every case**, with 263 changes across the 21 shorter windows. No rate was zero.

We calculated each median across individual cases. We report Christmas separately because the same window falls inside a longer holiday closure. These observations cannot establish a typical weekend for other companies or seasons, predict who will pay next, or measure whether a particular app's estimate was accurate.

## Reproduce the results

[Download the 28 rows of aggregates](feel-equity-perps-weekend-funding-2026-12.csv). All signed cost columns take the long's perspective. A negative net rate is a credit to the long.

Use Python 3.9 or later with New York time zone data. The tests read the included CSV and use synthetic samples. The third command uses the public API. The last compares the fresh aggregates with the published file.

```sh
python3 -m unittest -q test_funding.py
python3 summary.py
python3 funding.py --public-api > latest.csv
python3 summary.py latest.csv
```

The [calculation](funding.py) makes 28 read-only requests to Hyperliquid's public `info` endpoint. It needs no account or wallet. If historical coverage or the API changes, the new file can differ. The script stops on an incomplete window and never fills in a missing hour. To use your own saved responses locally, run `python3 funding.py --local /path/to/responses` with files named like `NVDA-20261218.json`. Each file should contain the raw response to `request_for("NVDA", 18)`.

### Window and units

- Each window runs from Friday 8 pm to Sunday 8 pm in New York. Count the hourly payments at Friday 9 pm through Sunday 8 pm inclusive. In December 2026, these correspond to Saturday 02:00 through Monday 01:00 UTC. We omit the partial hour after Sunday 8 pm.
- We request one additional payment at either end for boundary checks. The published sample includes 1,008 payments plus 336 for Christmas. Each timestamp must fall less than 60 seconds after or exactly on its hour. Duplicated hours, nonfinite rates, the wrong instrument or an out-of-range timestamp cause an error.
- Use the signed hourly `fundingRate` fraction in each history entry. One basis point (bp) is 0.01%. The sum of the 48 rates multiplied by 10,000 is the net cost in bp. Gross funding sums the absolute values and counts each transfer once. The long pays `(gross + net) / 2` and receives `(gross − net) / 2` in basis points.
- For a constant $1,000 reference size the long's funding cash flow equals `−$1,000 × sum(hourly rates)`. For an actual position still open at payment, use that hour's absolute quantity times the oracle price, multiplied by the signed rate, reversing the sign for a long. A live estimate can change hour by hour.
- Count a change when two adjacent nonzero rates have opposite signs. The alternative column drops zero hours first. Do not compare payments across contracts or over a gap between weekends.

### CSV fields

| Fields | Meaning |
| --- | --- |
| `contract`, `friday_ny`, `christmas` | Hyperliquid market identifier, start date in New York, holiday comparison flag (1 on Dec 25) |
| `hours`, `long_pays`, `short_pays`, `zero` | Number of payments measured and counts by direction |
| `both_sides_paid`, `changes`, `changes_skip_zero` | Whether both signs occurred (1 for yes), adjacent sign switches, switches after dropping zeros |
| `net_bps_paid_by_long`, `gross_bps` | Signed sum and sum of magnitudes in basis points |
| `first_nonzero_sign`, `net_sign` | +1 for long pays, −1 for short pays, 0 for no nonzero rate or zero net |
| Fields beginning with `inner_46_` | Same measures after removing the first and last payment |

## Sources and disclosure

- [Hyperliquid funding history API](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals) and [funding mechanics](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding). The historical responses were retrieved between 08:56 and 08:58 UTC on December 28, 2026. A second retrieval returned identical aggregates.
- [Market specifications](https://docs.trade.xyz/perpetuals/specifications-and-schedules/specification-index/) and [trading hours and risks](https://docs.feel.cash/perps/risks#trading-hours-weekends-and-holidays). Stock perps are derivatives. Trading them gives no shares or shareholder rights. Leverage can result in losing all margin on a position.
- Feel.cash routes stock perp orders to Hyperliquid and generally earns a fee when orders fill. These are public market rates. They contain no Feel user data. We publish calculations and aggregates only. Original market data remains subject to its provider's terms.
- We used AI assistance for the analysis, code and editorial work. A separate Ruby implementation checked the counts and sums. This is a historical illustration for research and education. It is not investment advice.

**Suggested citation**

Feel.cash (2026, December 28). *Who pays funding on stock perps over a weekend?* [Study and calculation files](https://github.com/gonzaloreciog/feel-stock-perps-funding/tree/v2026.12). Please include the operator, sample dates and constant-exposure assumption.

[Send a correction](mailto:hey@feel.cash) with the contract, timestamp and source or open a public issue without personal or account information.
