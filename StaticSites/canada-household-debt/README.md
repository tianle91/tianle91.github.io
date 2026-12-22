# Canadian Household Debt

A standalone dashboard for household debt balances and signs of financial stress.
The [Ontario Mortgage Stress](../canada-mortgage-stress/README.md) and [Mortgage
Rates & Costs](../canada-mortgage-rates/README.md) pages cover housing in more detail.

- **Household credit balances.** Statistics Canada table 38-10-0238-01, quarterly,
  seasonally adjusted, from 2000. Calculations keep the source values in millions
  of nominal Canadian dollars. The readout also shows published debt to income.
- **Non-mortgage credit stress.** Equifax's Q3 2026 Market Pulse is a curated
  report snapshot. Its debt total and delinquency rates use Equifax's credit
  records. Update this section and its source link together when a comparable
  report is reviewed.
- **Consumer insolvencies.** The OSB historical monthly workbook is discovered
  through the federal catalogue. Canada and Ontario counts are shown from 2000.
  A trailing twelve-month total uses twelve consecutive months and ends at the
  selected date. The display can switch to monthly filings.
- **Unemployment.** Statistics Canada table 14-10-0287-01, monthly, seasonally
  adjusted for the labour force aged 15 and over in Canada and Ontario.

Use the period menus or select a date in each chart. Each measure retains
its own coverage rather than truncating it to a date shared by other sources.

`make test all` validates and rebuilds from committed inputs offline. `make data`
refreshes the two Statistics Canada tables and the OSB workbook. Publication
requires complete periods and reconciled totals, and rejects a refresh that
shortens existing history. The Equifax snapshot is maintained in `src/page.html`.
`make snapshots` captures desktop and mobile review images.
