# Global Geopolitical Risk and Economic Impact Intelligence

How shipping chokepoint disruptions and conflicts move oil, food and fertiliser prices, which of nine economies are most exposed, and what an oil shock costs Pakistan.

Built from public data: IMF PortWatch, FRED, World Bank Pink Sheet and WDI, IMF CPI and exchange rates, UN Comtrade.

```
python -m ingest.run        # download every source into data/raw
python -m analysis.marts    # build and check the marts in data/marts
python -m pytest -q         # tests
```
