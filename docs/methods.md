# Methods

Every number in the report comes from code in `analysis/`. This page explains each method, the choices behind it and what it cannot show.

## 1. Event log

`events/events.csv` holds 39 events from May 2019 to December 2026. Each has a date, a category (military strike, shipping attack, chokepoint blockage, sanctions, supply policy, trade agreement, trade policy, energy infrastructure attack), a region, the main channel it could affect (oil, shipping, grain, FX), the chokepoint involved where there is one, and a source link. Links were checked when the file was built. Events are recorded as dated facts; there is no conflict score, no severity rating and no prediction.

Events less than four weeks apart share price windows (for example 28 Feb and 1 Mar 2026). The report flags these as overlapping, so their price moves cannot be told apart.

## 2. Event study (`analysis/event_study.py`)

**Daily markets (FRED):** Brent, WTI, Henry Hub, the broad dollar index and five exchange rates.

- Start: the last close before the event date.
- Move: the change to 1, 5 and 20 trading days after.
- Yardstick: the standard deviation of daily log returns over trading days −260 to −21 before the event, scaled by the square root of the horizon.
- z = log move ÷ yardstick. |z| ≥ 1.96 is flagged as unusual.
- A log return is undefined across a negative price (WTI settled at −$37.63 on 20 April 2020). When the yardstick window holds such a day, z is left blank and the move is not flagged; this affects WTI for event E07 only.

**Monthly commodities (Pink Sheet):** the change from the month before the event to 1 and 3 months after, against the spread of all same-length changes in the previous 60 months.

**What it cannot show:** a large z says the market moved more than usual; it does not prove the event caused it. Example: Henry Hub rose 319% on 12 January 2024, the day the US and UK struck the Houthis. The cause was a US winter freeze, not the Red Sea. The move is kept in the data and used here as a warning.

## 3. Chokepoint disruption (`analysis/chokepoints.py`)

- Data: IMF PortWatch daily transit counts for 28 chokepoints, by ship type, from AIS.
- Normal: each chokepoint's average daily transits from 1 January to 31 October 2023. That is the last period before the Red Sea attacks (November 2023) and the Hormuz closure (March 2026), and one fixed window keeps every percentage comparable.
- Now: the seven-day average transits on the latest date, against that normal.
- Diversion: Bab el-Mandeb stands for the Red Sea route and the Cape of Good Hope for the long way round. Suez and Bab el-Mandeb count largely the same ships, so they are not added together.

## 4. AIS undercount (`analysis/ais_gap.py`)

AIS depends on ships broadcasting their position. In a war zone many switch it off. For eight windows in 2026, PortWatch counts are set against independently reported counts (S&P Global Commodities at Sea, Lloyd's List Intelligence, UKMTO, US Central Command) for the same days (`events/hormuz_external_counts.csv`).

| Window | Reported a day | AIS a day | AIS share |
|---|---|---|---|
| Feb 2026 (before the war) | 135.0 | 78.2 | 58% |
| 1–25 Mar | 5.7 | 2.8 | 50% |
| 17–23 Aug | 16.3 | 5.0 | 31% |
| 16–22 Nov | 16.1 | 2.7 | 17% |
| 29 Nov–9 Dec | 33.8 | 3.9 | 12% |
| 5–11 Dec | 23.0 | 3.9 | 17% |

Counters count different things (all ships, ships over 10,000 dwt, non-Iranian ships, US-escorted ships), so the February ratio is a definitional gap. The fall from 58% to 12–17% is the dark-transit gap. The report therefore treats AIS counts at Hormuz as a lower bound.

## 5. Country exposure (`analysis/exposure.py`)

Plain ratios, so each can be traced to its source; no weighted index.

| Measure | Built from |
|---|---|
| Gulf fuel imports, % of GDP | Comtrade HS 27 imports from Saudi Arabia, UAE, Qatar, Kuwait, Iraq, Iran, Oman and Bahrain ÷ WDI GDP |
| Gulf share of fuel imports | The same imports ÷ HS 27 imports from the world |
| Net fuel trade, % of GDP | (HS 27 exports − HS 27 imports) ÷ GDP; positive means a net exporter |
| Food and fertiliser imports, % of GDP | HS 10 + HS 31 imports ÷ GDP |
| Reserves, months of imports | WDI FI.RES.TOTL.MO |
| Current account, % of GDP | WDI BN.CAB.XOKA.GD.ZS |

Some Saudi crude leaves through Yanbu on the Red Sea and some UAE crude through Fujairah on the Gulf of Oman, so "from the Gulf" is an upper bound on what must pass Hormuz.

**Check against 2026:** the rank correlation (Spearman) between exposure and the change in inflation from February 2026 to the latest month is 0.52 across the eight countries with data. Pakistan, India and Japan, the three most exposed importers, had the three largest rises after the US. The US rose 1.3 points with almost no Gulf exposure, so exposure explains part of the pattern, not all of it.

## 6. Pakistan pass-through (`analysis/pakistan.py`)

**Fuel import bill.** The 12-month log change of Pakistan's monthly HS 27 imports (Comtrade), regressed on the 12-month log change of Brent averaged over the two prior months. Using 12-month changes removes seasonality and slow trends in volume. Result: elasticity 1.00, 95% range 0.84–1.15, 73 months, R² 0.70. In plain words, within a year the bill moves one for one with the oil price; volumes barely respond.

**Inflation.** 12-month CPI inflation (IMF), regressed on the 12-month change in Brent priced in rupees six months earlier, plus inflation a year earlier. Fitted on data to February 2026 only. Result: 0.096 points of inflation per 1% rise in rupee oil, 95% range 0.016–0.175, R² 0.25. Oil explains only part of Pakistan's inflation; food, administered prices and monetary policy matter more.

Both regressions use Newey-West standard errors with 12 lags, because overlapping 12-month changes are autocorrelated.

**Scenario simulator** (Power BI what-if parameters):

- Extra fuel bill = 2025 bill × ((1 + oil rise)^elasticity − 1) + 2025 bill × freight share × freight rise
- Current account hit = extra bill ÷ 2025 GDP
- Extra inflation = coefficient × ln((1 + oil rise) × (1 + rupee fall)) × 100

Low and high values use the ends of the 95% ranges. The freight share starts at 9%, UNCTAD's estimate of transport costs as a share of import value (Review of Maritime Transport 2015).

**Back-test.** Fitted to February 2026, the inflation model was asked how much of the change in inflation since February the oil channel accounts for. Actual inflation (measured, like the model, as the 12-month log change) rose 3.6 points by April and 4.3 by May; the model's oil channel stayed near zero until August and peaked at 6.6 points (range 1.1–12.1) in October. The size is in the right range but the timing is wrong: Pakistan resets petrol prices every fortnight, so the 2026 shock reached prices within weeks, not the six months history suggests. That is why the simulator gives a within-a-year effect and no monthly path.

## 7. Warehouse and reconciliation (`warehouse/`)

The marts are built in SQL by dbt, in Google BigQuery or DuckDB from the same models, and then checked against the Python code in `analysis/`, which builds the same tables independently with Polars.

| Layer | Contents |
|---|---|
| Seeds | The nine countries, the seven focus chokepoints, event-study horizons, the nine daily price series |
| Staging (11 views) | One per raw table: names and types only, no logic |
| Intermediate (5 tables) | 2023 chokepoint normal; trading days numbered with daily log returns; commodity prices numbered with 1- and 3-month forward changes; one monthly exchange-rate series per country; monthly Brent |
| Marts (13 tables) | Everything the report reads except the three Pakistan regression tables |

Trading days and months are counted as row numbers, not calendar days, so "20 trading days after" and "trading days −260 to −21" mean exactly what they mean in the Python version.

**Reconciliation rule.** Same rows, columns and types; text, dates and flags identical; numbers equal to the 4th decimal. A planted error of 0.01 in one cell, one changed word or one missing row each stops the build (checked when the rule was written).

**Where the two engines differ.** Month truncation, date differences and quoting of the column name `group`. Four small macros in `warehouse/macros/portable.sql` cover them. BigQuery also reserves some words DuckDB allows as names (`GROUPS` failed the first BigQuery run as a CTE name), so names are kept neutral. BigQuery also rejects the logarithm of a negative number where DuckDB returns NaN, so log returns across a non-positive price are set to blank explicitly in both.

