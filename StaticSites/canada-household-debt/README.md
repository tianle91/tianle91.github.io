# Canadian Household Credit Stress

A standalone dashboard for late payments, mortgage write-offs and consumer insolvencies.
The [Ontario Mortgage Stress](../canada-mortgage-stress/README.md) page covers
reporting-bank arrears and power-of-sale activity.

- **Account arrears and mortgage write-offs.** CMHC's national mortgage and
  consumer credit trends workbook, based on Equifax data, supplies 90+ day
  rates by credit product (Data 7) and the share of mortgages rated as write-offs
  (Data 5). The page uses the published workbook history, starting in Q2 2022
  for the initial edition.
- **Consumer insolvencies.** The OSB historical monthly workbook supplies
  Ontario and Canada bankruptcy and proposal counts from 2000. The trailing
  twelve-month view sums consecutive published months. These are formal filings,
  distinct from a count of loan defaults.

Use the period menus or select a date in each chart. Each series keeps its
own reporting periods.

`make test all` validates and builds from committed inputs offline. `make data`
downloads the linked CMHC workbook and discovers the latest OSB workbook.
Both sources must validate before publishing a single snapshot. Update the
direct CMHC download URL in `src/fetch_data.py` when reviewing a new
[national workbook edition](https://www.cmhc-schl.gc.ca/professionals/housing-markets-data-and-research/housing-data/data-tables/mortgage-and-debt/mortgage-consumer-credit-trends-cmas).

`make snapshots` captures desktop and mobile review images.
