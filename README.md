# Global Geopolitical Risk and Economic Impact Intelligence

**When a shipping chokepoint closes or a conflict breaks out, how far do oil, food and fertiliser prices move, which economies are most exposed, and what does an oil shock cost Pakistan?**

Short answer, from public data to mid-December 2026:

- **The Strait of Hormuz has been effectively shut since 1 March 2026.** Ships seen on AIS are 96% below the 2023 normal (about 4 a day against 96). Independent counts are higher (16 to 34 a day in Nov–Dec), because many ships now cross with transponders off.
- **The Red Sea route is still diverted.** Bab el-Mandeb traffic fell from 75 ships a day in 2023 to 32–33 a day since 2024, while the Cape of Good Hope rose from 49 to 87–89.
- **Brent rose 34% in the five trading days after the 28 February strikes on Iran**, 6.5 times its normal five-day move. Only the March 2020 price war (−29%, 7.4×) moved it more. 11 of 39 logged events moved Brent beyond its normal range.
- **Pakistan is the most exposed of the nine economies.** Gulf fuel imports equal 3.6% of its GDP (2025), its reserves cover 3.8 months of imports, and its inflation rose 2.8 points between February and November 2026, the largest rise of the nine.
- **Scenario, not a forecast:** if oil rises 20% for a year, Pakistan's fuel import bill rises by about **$3.3bn** (range $2.8–3.9bn), roughly **0.8% of GDP**, and inflation by about **1.7 points** (range 0.3–3.2).

![Overview](docs/images/1_overview.jpg)

## Who it is for

A risk or treasury team at a Pakistani importer, a central-bank or finance-ministry analyst, or a commodity desk that needs to see, in one place, which events moved which prices, where shipping is actually blocked, and how much a given oil or freight shock would cost.

## The report (Power BI, 7 pages)

| Page | What it answers |
|---|---|
| **Overview** | Brent with every logged event, chokepoint traffic now, exposure ranking, Pakistan at oil +20%, Red Sea vs Cape diversion |
| **Events** | 39 dated events with sources; Brent five days later against its normal range; filter by type and region |
| **Energy & food** | Pick any event: moves in 9 markets (1, 5, 20 days) and 15 commodities (1 and 3 months); 15 price panels indexed to Feb 2026 |
| **Chokepoints** | 28 chokepoints by position, ships by type, Hormuz AIS undercount, seven chokepoints against their 2023 normal, tankers vs all ships |
| **Countries** | Exposure ranking by year with a switch between five measures (Gulf fuel, fuel share of imports, food and fertiliser, reserves, current account), exposure vs 2026 inflation change, country ledger, inflation small multiples |
| **Pakistan** | Sliders for oil, freight, freight share and rupee; bill, current-account and inflation ranges; waterfall; back-test; fuel bill vs Brent since 2019 |
| **Event file** | Drill-through from any event: Brent ±60 days, market-move matrix, the chokepoint ±120 days, commodities three months on |

<table>
<tr><td><img src="docs/images/2_events.jpg"></td><td><img src="docs/images/3_energy_food.jpg"></td></tr>
<tr><td><img src="docs/images/4_chokepoints.jpg"></td><td><img src="docs/images/5_countries.jpg"></td></tr>
<tr><td><img src="docs/images/6_pakistan.jpg"></td><td><img src="docs/images/7_event_file.jpg"></td></tr>
</table>

The report reads the Parquet marts in `data/marts` straight from this repository, so it opens with no local setup: open `powerbi/Geopolitical_Risk.pbip` in Power BI Desktop and refresh.

## Data (all public, no keys)

| Source | What | Grain |
|---|---|---|
| IMF PortWatch | Transits through 28 chokepoints by ship type, from AIS | Daily, Jan 2019 – Dec 2026 |
| FRED | Brent, WTI, Henry Hub, broad dollar, 5 exchange rates | Daily |
| World Bank Pink Sheet | 15 commodities: energy, food, fertiliser, gold | Monthly |
| World Bank WDI | GDP, reserves, current account, trade shares | Annual |
| IMF CPI and ER | Inflation (all items, food, housing/energy, transport) and exchange rates, 9 countries | Monthly |
| UN Comtrade | Fuel, cereal and fertiliser imports by partner; Pakistan monthly fuel imports | Annual and monthly |
| Event log | 39 events, each with a source link (`events/events.csv`) | Daily |
| Independent Hormuz counts | Lloyd's List, S&P, UKMTO, CENTCOM figures to test AIS coverage | Windows in 2026 |

## Method in brief

- **Event study:** price change from the last close before an event to 1, 5 and 20 trading days after, divided by that market's normal volatility over the prior year. |z| ≥ 1.96 is flagged as unusual. A big move shows the market reacted; it does not prove the event caused it.
- **Chokepoint disruption:** seven-day average transits against each chokepoint's own Jan–Oct 2023 average, the last stretch before the Red Sea attacks.
- **AIS check:** PortWatch counts set against independently reported counts for the same days.
- **Exposure:** plain ratios, not a weighted score. Gulf fuel imports as a share of GDP, net fuel trade, food and fertiliser imports, reserves, current account.
- **Pakistan pass-through:** elasticity of the monthly fuel bill to Brent, and inflation response to Brent priced in rupees, both with Newey-West standard errors and reported as ranges. The inflation model is fitted on data to February 2026 only and back-tested on what followed.

Full detail: [methods](docs/methods.md) · [data quality and limits](docs/data_quality.md) · [ten-question test](docs/ten_question_test.md) · [Pakistan policy memo](docs/pakistan_policy_memo.md)

## What the back-test showed

The model gets the size of the oil effect on Pakistan's inflation roughly right but the timing wrong. Pakistan's inflation rose about 4 points by May 2026; the model's oil channel peaked at 6.6 points (range 1.1–12.1) in October. History says oil reaches prices about six months later, but in 2026 it arrived within weeks because Pakistan resets petrol prices every fortnight. So the simulator reports a within-a-year effect and makes no monthly-path forecast.

## Run it

```
pip install -r requirements.txt
python -m ingest.run        # download every source into data/raw
python -m analysis.marts    # build and check the 16 marts in data/marts
python -m pytest -q         # tests
```

A GitHub Actions workflow runs the tests on every push and, on the 3rd of each month, rebuilds every mart from the live sources and compares it with the committed version.

## Repository

```
ingest/      one loader per source, plus run.py
analysis/    chokepoints, AIS gap, event study, exposure, Pakistan pass-through, marts, data checks
events/      events.csv (39 sourced events), hormuz_external_counts.csv
data/marts/  16 Parquet tables read by the report
tests/       method tests, mart tests, rebuild comparison
powerbi/     Power BI project (PBIP)
docs/        methods, data quality, ten-question test, policy memo, screenshots
```
