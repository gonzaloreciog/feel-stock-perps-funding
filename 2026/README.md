# Stock perp funding on weekends and weekdays

**Feel.cash · December 28, 2026 · Seven equity perpetuals on Hyperliquid**

Who pays funding on stock perps over a weekend? **Longs and shorts both paid at least once in 277 of 280 weekend observations**, compared with 106 of 280 midweek observations. Each observation covers 48 hours for one trade[XYZ] contract. The 280 pairs come from 40 weeks and seven contracts.

[Read the two-page report (PDF)](https://github.com/gonzaloreciog/feel-stock-perps-funding/releases/download/v2026.12-matched/feel-stock-perps-funding-weekends-vs-weekdays-2026.pdf) · [See the 280 pairs](matched-48h.csv) · [Download the CSV](https://github.com/gonzaloreciog/feel-stock-perps-funding/releases/download/v2026.12-matched/feel-stock-perps-funding-weekends-vs-weekdays-2026.csv) · [Understand hourly funding on Feel](https://docs.feel.cash/perps/fees-and-funding#weekend-funding-on-stock-perps)

## Did weekends have higher funding?

It depends on what you measure. Each time the direction changed, a long could recover some of what it had paid earlier. We looked at the size of all transfers and at the amount left after offsetting payments.

| Measure per 48 hours | Midweek | Weekend |
| --- | ---: | ---: |
| Both sides paid in different hours | 106 / 280 | 277 / 280 |
| Median changes of payer | 0 | 10 |
| Median gross transfers, basis points | 4.05 | 7.25 |
| Median net payment by longs, basis points | 3.75 | 1.84 |
| Longs paid on net | 256 / 280 | 214 / 280 |
| The side paying more often received on net | 7 / 280 | 47 / 280 |

For example, on **xyz:NVDA from December 18 to 20**, longs paid in 27 hours and shorts paid in 21. The payer changed 18 times. Gross transfers came to 14.76 basis points. Longs received a net 2.44 basis points at constant exposure. In the midweek window for that same contract they paid 7.01 basis points. A basis point is 0.01%.

## The first comparison used January through November

We already knew the results of [three December weekends](https://github.com/gonzaloreciog/feel-stock-perps-funding/tree/v2026.12) when we designed this comparison. We chose the earlier months as our primary test before collecting this history. For each contract in each week we asked whether the sum of absolute hourly rates was higher over the weekend.

| Period in 2026 | Weeks | Pairs | Weekend higher | Equal | Weekend lower | Median midweek gross | Median weekend gross | Median paired difference |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| January to November | 37 | 259 | 184 | 0 | 75 | 4.27 | 7.28 | +1.97 |
| December | 3 | 21 | 20 | 0 | 1 | 3.00 | 6.29 | +2.74 |
| Combined | 40 | 280 | 204 | 0 | 76 | 4.05 | 7.25 | +2.00 |

The last three columns use basis points. In the earlier 37 weeks, both sides paid in 256 weekend windows and 96 midweek windows. The 21 December weekend rows overlap the earlier publication and should only be counted once. We checked all 26,880 hourly settlements in the combined comparison. [All pairs were complete](coverage-2026.csv).

## How consistent was the result?

| Contract | Weekend gross higher | Median paired difference in basis points | Both sides paid midweek | Both sides paid on weekend |
| --- | ---: | ---: | ---: | ---: |
| xyz:AAPL | 28 / 40 | +1.22 | 25 / 40 | 39 / 40 |
| xyz:AMZN | 28 / 40 | +2.00 | 5 / 40 | 39 / 40 |
| xyz:GOOGL | 26 / 40 | +1.43 | 6 / 40 | 40 / 40 |
| xyz:META | 28 / 40 | +2.15 | 16 / 40 | 40 / 40 |
| xyz:MSFT | 35 / 40 | +1.55 | 22 / 40 | 39 / 40 |
| xyz:NVDA | 28 / 40 | +3.00 | 12 / 40 | 40 / 40 |
| xyz:TSLA | 31 / 40 | +3.94 | 20 / 40 | 40 / 40 |

- **One result per week.** The median of the seven paired differences was positive in 28 of 37 weeks before December and 31 of 40 weeks overall. Contracts share trading conditions.
- **Dropping the first and last hour.** Using the [middle 46 hours](matched-46h.csv) of each window, weekend gross was higher in 176 of 259 pairs before December. Across all 280 pairs it was higher in 195, equal in one and lower in 84. The median difference was +1.63 basis points overall.
- **Different market rules.** We also separated periods around the operator's [April 30 oracle change](https://docs.trade.xyz/perpetuals/changelog/oracle-time-constant-updates/) and [August 13 change to session hours](https://docs.trade.xyz/perpetuals/changelog/equities-internal-session-hours/). This extra check leaves out the two transition weeks. Weekend gross was higher in 73 of 84 pairs before the first change, 41 of 77 between changes and 87 of 105 after the second. The [median differences](timing-check.csv) were +6.59, +0.17 and +2.19 basis points. The middle period was close to even. This comparison cannot tell us what caused the differences.

## Comparing like periods

We used seven US stocks with a perpetual contract on trade[XYZ] throughout the sample. This is a fixed group of large technology stocks. It tells us little about a newly listed market, a small company, a different exchange or a portfolio held in different proportions.

Each pair compares the **same contract in the same week**. Times below are local to New York.

| Window | Start, excluded | First payment | Last payment, included |
| --- | --- | --- | --- |
| Weekday | Tuesday 8 pm | Tuesday 9 pm | Thursday 8 pm |
| Weekend | Friday 8 pm | Friday 9 pm | Sunday 8 pm |

We started with all 52 Fridays in 2026. [Ten weeks](calendar-2026.csv) had at least one Nasdaq closure or early close between Tuesday and the next Monday, inclusive. Two other weekends lasted 47 or 49 hours with the clock change. We dropped those 12 weeks. December 25 was part of the separate [holiday comparison](../README.md).

These are fixed clock windows. The weekday window includes hours outside the regular stock session. We did not try to reconstruct each historical oracle schedule. Funding rules, market conditions and liquidity can change. Matching on contract and calendar week leaves many other differences. Several contracts can move together and several weeks can reflect the same conditions.

### Measuring funding

A positive hourly funding rate means longs pay shorts. A negative rate means shorts pay longs. For each of the 48 hourly settlements we use the published rate as a decimal fraction, with no second conversion from eight hours and no additional multiplier.

- **Gross funding in basis points** equals 10,000 times the sum of absolute rates. Each transfer counts once. This measures the amount exchanged in both directions per unit of constant exposure.
- **Net funding paid by the long** equals 10,000 times the sum of signed rates. A negative result means the long received a net payment. A short with the same exposure has the opposite result. One basis point is 0.01%.
- **Paired difference** is weekend gross funding minus weekday gross funding. We compute each difference before taking its median. Subtracting the two separate medians can give another number.
- **Changes of payer** count adjacent hourly payments with opposite nonzero signs. One or more zero rates interrupt a run. Changes across windows never count.

Real payments depend on the position size and the oracle price at settlement. We held the reference notional constant for comparison. No account data, order costs, mark-to-market returns or liquidation assumptions enter the calculation.

## Data files

Each row identifies a trade[XYZ] contract, the Friday in New York and the number of hours **per window**. A pair has two windows. The `weekday_` and `weekend_` fields use the same definitions.

| Field after prefix | Meaning |
| --- | --- |
| `long_pays`, `short_pays`, `zero` | Hours with a positive, negative or zero rate |
| `both_sides_paid` | 1 if both directions occurred at least once, otherwise 0 |
| `changes` | Number of changes of payer between consecutive hours |
| `net_bps_paid_by_long` | Signed sum in basis points |
| `gross_bps` | Sum of rate magnitudes in basis points |
| `more_often_received_net` | 1 if the side that paid in more hours received funding on net, otherwise 0, including ties |

The last column, `weekend_minus_weekday_gross_bps`, is the paired difference. [The 46-hour table](matched-46h.csv) repeats the comparison without the first and last settlement of either window. It uses the same contracts and dates. Do not combine the two tables as additional observations.

## Reproduce the calculation

Use Python 3.9 or later with IANA timezone data. The code only needs the standard library. Run from this directory. The CSVs are ready to use. To repeat the calculation, work in a separate copy so you can compare outputs with the [dated release](https://github.com/gonzaloreciog/feel-stock-perps-funding/releases/tag/v2026.12-matched).

```sh
python3 -m unittest -v test_matched
python3 collect.py --sample
python3 collect.py
python3 analyze.py
python3 timing.py
```

The sample reads two public history responses. The full run makes up to 105 requests including the two samples, one at a time with a 15-second pause between downloads. Allow about half an hour. No account or wallet is needed. Rerunning the collector reuses completed files in `cache/` after checking their request details and SHA-256 digests. To obtain a fresh set, start in a clean copy.

The collection ran on December 28, 2026 from 12:36 to 13:04 UTC. The history endpoint limits the number of results. We group at most three consecutive calendar weeks per request, including extra observations outside the windows. The analysis retains just the scheduled hourly payments. It checks contract identity, order, finite values and timestamps within the first minute of each hour. A missing hour excludes the pair and appears in [the coverage table](coverage-2026.csv). Missing data is never filled with zero. Future revisions to the upstream data or coverage can change a rerun.

The analysis also writes `summary-48h.json` and `summary-46h.json` with quarterly and per-contract breakdowns. The timing check writes `timing-check.csv`. Aggregation of funding rates uses decimal arithmetic. We checked the results independently in Ruby and compared the 21 previously published December observations with this extraction.

## Sources and disclosure

- [Hyperliquid historical funding rates](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals#retrieve-historical-funding-rates) and [funding conventions](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding).
- [Nasdaq holiday calendar](https://www.nasdaq.com/market-activity/stock-market-holiday-schedule) and [NYSE 2026 closures and early closes](https://ir.theice.com/press/news-details/2025/NYSE-Group-Announces-2026-2027-and-2028-Holiday-and-Early-Closings-Calendar/default.aspx).
- [Current market specifications from the operator](https://docs.trade.xyz/perpetuals/specifications-and-schedules/specification-index/) and [how funding works on Feel](https://docs.feel.cash/perps/fees-and-funding#weekend-funding-on-stock-perps).

Feel.cash routes stock perp orders to Hyperliquid and generally earns a fee when orders fill. We used AI assistance to prepare this study. These calculations are based on public market data. Rights in upstream data remain with its providers. This is historical research. Leveraged positions can lose all their margin.

[Send corrections](mailto:hey@feel.cash) with the contract, date and source. Please omit personal or account information.
