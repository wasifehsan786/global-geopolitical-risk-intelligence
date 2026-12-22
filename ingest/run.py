"""Download every source into data/raw. Run: python -m ingest.run"""
import time

from ingest import comtrade, fred, imf, pinksheet, portwatch, worldbank

STEPS = [("IMF PortWatch chokepoints", portwatch.run),
         ("FRED energy and exchange rates", fred.run),
         ("World Bank Pink Sheet", pinksheet.run),
         ("World Bank WDI", worldbank.run),
         ("IMF CPI and exchange rates", imf.run),
         ("UN Comtrade annual imports", comtrade.run),
         ("UN Comtrade Pakistan monthly fuel imports", comtrade.run_monthly)]

if __name__ == "__main__":
    for name, step in STEPS:
        t = time.time()
        step()
        print(f"{name}: done in {time.time() - t:.0f}s")
