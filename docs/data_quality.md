# Data quality and limits

## Checks that run on every build

`analysis/checks.py` validates each mart with Pandera before it is written; a failed rule stops the build.

- Event IDs unique, every event has an https source link.
- Chokepoint transits non-negative and unique per chokepoint and day; every chokepoint has a positive 2023 normal.
- Event moves unique per event, series and horizon, and inside −90% to +500%.
- Commodity prices positive and unique per commodity and month.
- Gulf share of fuel imports between 0 and 100%.
- Exchange rates positive; inflation between −30% and 100%.
- Every Pakistan estimate sits inside its own 95% range.

The dbt warehouse adds 69 data tests at every layer (unique keys, relationships, ranges, and three checks on the data: a complete 2023 normal for every focus chokepoint, the Hormuz closure visible, every event since 2019 reaching a price move). Each SQL mart is then reconciled with the independent Python build; any difference stops the build.

`tests/` adds method tests on hand-built inputs (event-study start point, z-scores, disruption against normal, AIS share) and checks on the committed marts (all 16 present, keys resolve, Hormuz closure visible, nine countries, ranges ordered, no NaN anywhere). The monthly GitHub Actions run re-downloads every source, rebuilds the marts and fails if a table loses rows or changes columns.

## Known gaps and how they are handled

| Gap | Effect | Handling |
|---|---|---|
| AIS undercounts Hormuz in 2026 (dark transits) | PortWatch shows about 4 ships a day; independent counts show 16–34 | Shown side by side on the Chokepoints page; AIS treated as a lower bound |
| Dated Brent (EIA via FRED) runs above futures | December spot is several dollars above the futures prices quoted in news | Labelled as dated Brent spot |
| World Bank API returns errors for multi-country requests | Loader asks one country at a time with retries | Built into `ingest/worldbank.py` |
| WDI energy-import dependence missing for Pakistan | Cannot use that ratio for Pakistan | Exposure uses Comtrade fuel imports instead |
| UN Comtrade has no UAE data after 2023 | UAE missing from the 2024–25 ranking | UAE shown at its 2023 value and marked as the latest available year |
| UAE and Saudi Arabia are net fuel exporters | "Gulf fuel imports" ranks them as if exposed | Coloured as net exporters; net fuel trade shown in the ledger |
| Pakistan monthly fuel imports end Jan 2026 (Comtrade lag) | Simulator base is the 2025 annual bill | Stated on the Pakistan page |
| US CPI sub-indices (housing/energy, transport) stop in Dec 2024 in the IMF series | Not used for the US | Country comparison uses all-items inflation |
| PortWatch query service has a shared per-minute quota | Paged downloads stall | Loader uses the cached ArcGIS Hub CSV export |
| FRED rejects custom user-agent strings | Requests are cut off | Loader uses the default client |
| Events close together share price windows | Their moves cannot be separated | Flagged as overlapping in the event file |
| Other news in the same window (e.g. the Jan 2024 US freeze) | A large z is not proof of cause | Stated on the Events page and in the methods |
| WTI settled at −$37.63 on 20 Apr 2020 | Daily log returns undefined for two days; the first version produced NaN z-scores for event E07 and flagged them as unusual | Found by the warehouse reconciliation; z now blank when its window holds an undefined return, and a test rejects NaN in any mart |
| Saudi and UAE crude partly avoids Hormuz (Yanbu, Fujairah) | Gulf-sourced share overstates Hormuz dependence | Described as an upper bound |

## Freshness at the last build

- Ship transits to 13 Dec 2026; daily prices to 15–18 Dec 2026.
- Pink Sheet to Nov 2026.
- IMF inflation to Sep–Nov 2026 depending on country; exchange rates to Oct–Nov 2026.
- Comtrade annual to 2025 (UAE 2023); Pakistan monthly to Jan 2026.
