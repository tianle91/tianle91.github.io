# U.S. Treasury Debt & Interest Costs

The dashboard links to the U.S.–Canada yield curve and covers three measures
from Treasury Fiscal Data. Every amount is nominal U.S. dollars.

- **Debt mix:** Monthly Statement of the Public Debt (MSPD), Table I. The
  denominator is marketable debt held by the public. Bills and floating-rate
  notes use the same holder definition. History begins January 2015.
- **Upcoming maturities:** MSPD Table III, latest matching month end. The
  3-, 6-, and 12-month windows are cumulative through the respective calendar
  month ends. Balances cover all holders because the security detail table
  does not split ownership. Null reopening balances are omitted and each
  security category reconciles to its official outstanding subtotal. Average
  maturity and time to rate reset use outstanding balances as weights. The
  reset estimate uses maturity for bills and fixed-rate securities, and the
  midpoint of a weekly reset cycle (up to 3.5 days) for floating-rate notes.
- **Budget outlays:** September Monthly Treasury Statement Table 9,
  budget function totals for net interest and national defense. September
  fiscal-year-to-date amounts are full fiscal years. History starts in FY2015.

Run `make data` to retrieve, validate and build a new snapshot. This uses the
official Treasury API and publishes only after all three tables reconcile.
`make test all` uses the committed snapshot and runs offline.
`make snapshots` captures the desktop and mobile layout for review.
