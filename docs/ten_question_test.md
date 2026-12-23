# Ten-question test

| # | Question | Answer for this project |
|---|---|---|
| 1 | **Real problem** | Chokepoint closures and conflicts raise import bills, freight and inflation for economies that buy fuel and food by sea. In 2026 the Strait of Hormuz has been effectively closed since 1 March and the Red Sea route has been diverted since late 2023. |
| 2 | **Stakeholder** | Risk and treasury teams at Pakistani importers, analysts at the State Bank of Pakistan or the Ministry of Finance, and commodity desks. |
| 3 | **Business impact** | Pakistan's fuel import bill was $16.7bn in 2025 and moves one for one with oil; a 20% oil rise costs about $3.3bn a year, roughly 0.8% of GDP, against reserves of 3.8 months of imports. |
| 4 | **Data** | IMF PortWatch (daily transits, 28 chokepoints), FRED, World Bank Pink Sheet and WDI, IMF CPI and exchange rates, UN Comtrade, 39 sourced events, eight independent Hormuz counts. All public; no synthetic data. |
| 5 | **Data quality** | 69 dbt data tests across staging, intermediate and mart layers; every SQL mart reconciled with an independent Python build (this caught a NaN bug in the first event study); Pandera rules; 15 Python tests; monthly rebuild-and-compare in CI. Known gaps are listed in `data_quality.md`, the largest being the AIS undercount at Hormuz. |
| 6 | **Analysis methods** | Event study against each market's own volatility; disruption against a fixed 2023 normal; AIS-vs-reported comparison; plain exposure ratios; pass-through regressions with Newey-West errors; an out-of-sample back-test. |
| 7 | **Evidence: proven vs uncertain** | Measured: transit collapses, price moves and their size against normal, exposure ratios, the bill elasticity (range 0.84–1.15). Uncertain: what caused a given price move; the inflation pass-through (range 0.016–0.175, R² 0.25) and its timing, which the back-test showed was wrong in 2026. |
| 8 | **Solution** | A seven-page Power BI report: where traffic is blocked now, which events moved which prices, which countries are exposed, and a Pakistan scenario simulator for oil, freight and rupee shocks with ranges. Plus a policy memo for Pakistan. |
| 9 | **Measurement** | The inflation model was fitted before the shock and tested on what followed: the size was in range, the timing was not. Each monthly rebuild adds observations, so the same comparison can be rerun as new CPI data arrive; the exposure ranking is checked against realised inflation changes (Spearman 0.52). |
| 10 | **Communication** | One-line answers on the Overview, ranges instead of point forecasts, every event linked to its source, limits stated on the page where they matter, and a one-page memo with options for decision-makers. |

Nothing here is a forecast of war or prices, and no result claims an organisation achieved an improvement.
