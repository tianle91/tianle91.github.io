# Mortgage Rates & Costs

A standalone page focused on Greater Toronto benchmark prices, Canadian mortgage
lending rates, historical payment comparisons and an adjustable payment scenario.
Arrears and power-of-sale measures live on the separate
[Mortgage Stress](../canada-mortgage-stress/README.md) page.

## Inputs and refresh ownership

`data/series.json` was split from the previously combined committed dataset,
retaining the original acquisition timestamp and every benchmark/rate observation.
`make data` now independently obtains the current official CREA workbook and
Bank of Canada history through the moved, existing validated source parsers.
Every required input must validate before content-aware atomic publication.
`make test all` stays offline. No dependency changes are required.

`data/rate-context.json` is a separately reviewed, dated snapshot of the December 9
policy announcement and RBC prime/special offers checked December 10, 2026.
Its dates remain visible. Monthly refresh does not silently relabel or update this
curated snapshot: check the linked official pages and update its values and
checked/effective dates together. Bank API observations can lag an announcement.
The advertised offers are conditional purchase/switch examples for amortizations
up to 25 years, not market averages. No current lending-rate nowcast or uncertainty
interval is fabricated in this split; that requires a separately validated model.

## Payment scenario

The calculator starts at the final common historical price/rate observation.
Change price, fixed rate, down payment (20% or more), and amortization locally.
Buttons restore the observed mortgage rate or apply the explicitly dated advertised
fixed-rate example. Inputs never modify the historical chart data. The result is
principal and interest only, using Canadian fixed-rate semi-annual compounding;
taxes, fees, maintenance and insurance are excluded. A 30-year scenario uses the
entered rate; advertised terms/eligibility must be checked separately.

## Toronto benchmark prices and borrowing costs

One coordinated figure compares the **Greater Toronto (TRREB) composite MLS®
HPI benchmark** with **Canada-wide uninsured fixed mortgage rates, terms of five
years and over**. Greater Toronto is not City of Toronto alone. Benchmark prices are a quality-adjusted measure, separate from average sale prices.

- **Original amounts:** benchmark dollars, monthly principal-and-interest dollars and mortgage percentages in vertically
  aligned plots with the same monthly time axis and inspection cursor. Each has
  its own labelled original-unit axis; dollar prices and rates are not rebased
  onto an arbitrary common scale.
- **Relative growth (default):** benchmark price and estimated mortgage-payment
  burden, both indexed to 100 in the first shared month. Every month's payment
  uses that month's observed mortgage rate, not one fixed reference rate. The
  readout shows the original benchmark price, applicable mortgage rate, monthly
  principal-and-interest payment, and both indexes. The down payment is held at
  20% and amortization at 25 years throughout. Mortgage rates appear in a lower panel.

For example, a payment index of 200 means twice the first month's estimated
payment. If payments rise faster than benchmark prices, the change in borrowing
costs has added to the modelled payment burden. This is a derived payment
comparison, not a market valuation, inflation adjustment, total cost of ownership
or income-based affordability index. It excludes taxes, maintenance, condo fees,
insurance and transaction costs. Each month models a fresh loan at that month's
rate; it does not track an existing loan or predict rates at renewal.

For a nominal annual mortgage rate `r` (as a fraction), the equivalent monthly
rate is `i = (1 + r/2)^(1/6) - 1`, using Canadian fixed-rate semi-annual
compounding. With `n = 300` monthly payments, the payment factor is
`a(r) = i / (1 - (1+i)^(-n))`; at zero interest it is `1/n`. Monthly payment is
`benchmark × 0.8 × a(r)`. The price index is `benchmark / first benchmark × 100`;
the payment index is `payment / first payment × 100`. The calculation is checked
against FCAC's published example: a $300,000 loan, 25 years, 5% produces
$1,744.81/month. Additional tests hold price constant to isolate the effect of
historical rates and hold rates constant to confirm the two indexes coincide.

The November 2026 CREA download supplies a single revised vintage of monthly
non-seasonally-adjusted `GREATER_TORONTO / Composite_Benchmark` observations,
January 2005–October 2026. Historical revisions are preserved as one consistent
vintage; separate past reports are not joined. The Bank of Canada series
`V122667786` supplies January 2013–September 2026. It measures rates on funds
advanced by chartered banks, including renewals/refinancing; it is not a posted
rate, policy rate, Toronto-specific quote or outstanding-balance rate.

Both views use their exact common window, **January 2013–September 2026**.
October's benchmark is retained in the source JSON but has no matching rate and
is not plotted or used for a payment estimate. There is no interpolation,
carry-forward, forecast or rate substitution. Hover/tap and keyboard arrows
inspect all panels together; changing views preserves the selected month. Home/End jump to the first/last common month.

Explicit `make data` discovers the current official CREA ZIP link and parses
`Not Seasonally Adjusted (M).xlsx` with the already-declared `openpyxl` dependency.
Only the Toronto composite benchmark column is selected, not the national
aggregate, an HPI index level or average sale prices. Coverage must reach the
month preceding the release vintage. The Bank of Canada Valet history is
checked against an independently requested latest observation. Missing data,
changed definitions or failure of either source aborts publication of the whole
combined dataset. Offline builds/tests use the committed observations. Fixtures
retain the exact Toronto worksheet values (other boards omitted) and the rate
API response. Existing arrears, average-price and power-of-sale observations
were preserved when these two new series were acquired on November 25, 2026.


## Build and review

- `make test all`: source/parser, publication and standalone build checks.
- `node tests/test_mortgage_costs.cjs`: FCAC reference payment, zero rate,
  historical monthly rates and exact-month joining without forecasts.
- `make data`: explicit benchmark/rate refresh, then offline build.
- `make snapshots`: desktop/mobile captures of the default page, borrowing-cost
  chart and payment scenario. Install a browser only via `make snapshot-browser`.

[Desktop](tests/snapshots/desktop.jpg) · [Mobile](tests/snapshots/mobile.jpg) ·
[Borrowing costs](tests/snapshots/borrowing-cost-desktop.jpg) ·
[Scenario](tests/snapshots/scenario-desktop.jpg)
