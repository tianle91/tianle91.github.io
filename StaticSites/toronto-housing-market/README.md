# Toronto Housing Market Conditions

Two views share one chart layout. **All housing** shows the TRREB GTA market
total. **Condos** offers the TRREB GTA total, City of Toronto, and Toronto C07.
The published figures describe MLS resale market activity and market context
for comparable-sale research.

Sales and new listings are monthly flows. Active listings are a month-end
stock. The selected month shows those counts, year-over-year changes where
available, the raw sales-to-new-listings ratio, average listing days,
sale-to-list ratio and median price. The chart fits each count independently
over a fixed six-month window using ordinary least squares on monthly indices.
It displays those fitted segments without extrapolation or seasonal adjustment.
The public tables do not provide comparable sales by floor area, showings,
occupancy, ownership or enough detail to match relistings.

## Data and refresh

The initial snapshot is December 2024 to November 2026. The current report page identifies the latest release. The monthly report
URLs follow the public archive’s naming convention. Every row
links to its original report. Reports use as-published figures and TRREB notes
a historical coverage revision after more boards joined PropTx. Earlier
archived vintages were not recast. Review this limitation before interpreting
long-range trends or comparing across the coverage change.

- `make data` discovers the latest monthly PDF and fetches its 24-month window.
- `../.venv/bin/python src/fetch_data.py --end 2026-11` reproduces the selected
  window. Add `--pdf-dir /path/to/pdfs` to parse archived `YYMM.pdf` copies.
- `make test all` validates the snapshot and builds from committed inputs offline.
- `make snapshots` captures desktop and mobile with the shared browser tooling.
