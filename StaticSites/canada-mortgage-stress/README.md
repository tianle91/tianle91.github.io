# Ontario Mortgage Stress

A focused page for **Ontario bank mortgage arrears**, **GTA power-of-sale activity**,
and **Ontario registered power-of-sale transfers**. The existing published URL is
preserved. Rates, benchmark prices and payment calculations now live in
[Mortgage Rates & Costs](../canada-mortgage-rates/README.md).

## Interface

The main chart shows monthly CBA reporting-bank mortgage accounts three or more
months overdue. Ontario is shown by default, with optional Canada comparison.
The readout shows both count and rate from January 2021 through September 2026.
The CBA parser checks each rate against its account counts and the last month
against the PDF summary. To move to a new CBA edition, review its reporting
coverage and update the URL and expected terminal month in `src/bank_arrears.py`.

The CMHC Fall 2026 forecast remains an independently labelled dashed line through
June 2027, including overlap with the newer observations. Hover/tap or keyboard
arrows inspect the published figures. Under the chart, CMHC lender-type data and
Equifax's balance-based delinquency rate provide context. The equity and renewal
section uses dated Equifax and Bank of Canada estimates.

The two housing pages cross-link through a shared navigation row. Existing
benchmark and borrowing-cost hash links redirect to the corresponding section on
the rates page. Existing arrears and power-of-sale links remain on this page.

## Data and limits

The broader CMHC and historical TRREB tables remain in the committed input for
provenance and compatibility with the existing source checks. They are not
shown as extra series. CREA benchmark and Bank of Canada rate inputs and their
refresh tests have moved to the rates project, which refreshes independently.

The **GTA power-of-sale listings** panel has two separate source choices:

- **Homeleader (default):** residential homes in Toronto, Peel, York, Durham
  and Halton, January 2025 onward. Downloaded directly from the publisher's
  aggregate CSV. Use `new_listings`, not `listed` (which includes relistings).
  Concurrent listings for a property count once; a return within 60 days is
  treated as the same listing period. Detection uses public listing remarks
  and can miss undisclosed lender sales. This remains publisher-derived MLS
  analysis, not direct access to the MLS feed.
- **Valery:** the original screenshot's 24 monthly listing-event counts,
  October 2024–September 2026. New MLS numbers count again, so these counts
  cannot be combined with Homeleader's history. This fixed October 28, 2026
  report edition is preserved in `data/valery-gta-power-of-sale-2026-10.csv`,
  a reviewed transcription of the numerical table, verified November 21, 2026.
  The site blocks automated HTTP downloads; newer editions require review.

Homeleader's current month is hatched and explicitly labelled **to date** in
inspection and the table. The summary compares the latest complete month with
that month a year earlier, when available; it never compares a partial month
against a full month. The feed's timestamp anchors required terminal coverage.
The downloaded December 9 UTC snapshot covers January 2025–December 2026,
with December incomplete. Counts and past months may be revised by the provider.

The separate **Ontario power-of-sale transfers** panel uses Teranet's Q1 2026
Market Insights, Figure 4A. Its 11 annual observations cover 2015–2025. These
are registered completed transfers, not new MLS listings or active inventory.
The parser reads the original report's embedded numerical chart JSON, without
executing scripts or estimating image heights. It fetches that fixed report
edition directly during refresh; discovering newer report editions is manual.
No monthly or 2026 transfer history is inferred.

All count plots use their own zero-based axes and published reporting windows;
none extends or rebases the arrears/price plot. Hover/tap or keyboard arrows
inspect counts; Home/End jump to the edges. Expandable tables expose every
observation. Source, geography, counting method and reporting window remain
visible beside each chart.

Both public CSV alternatives were tested successfully over HTTP on November
21, 2026 local time. Homeleader was selected for its longer history (January
2025 versus PropertyMesh's October 2025). Only Homeleader is integrated;
PropertyMesh is not silently substituted if the source fails. Neither source
is a direct MLS connection. New-source failures abort refresh before publishing.
The original CMHC/TRREB data were preserved while adding these new sources.


## Build, refresh and review

`make test all` builds and tests committed inputs offline. `make data` explicitly
refreshes the existing CMHC/TRREB/distress sources and rebuilds only after all
required inputs validate. No network is used by normal builds or tests.
`node tests/test_timeline.cjs` checks date math and observation boundaries.

`make snapshots` captures desktop/mobile defaults, power-of-sale listings and
registered transfers using the shared Snapshotter. All six captures must pass
font/geometry readiness, JavaScript and overflow checks before publication.
Browser installation remains explicit through `make snapshot-browser`.

[Desktop](tests/snapshots/desktop.jpg) · [Mobile](tests/snapshots/mobile.jpg) ·
[Listings](tests/snapshots/power-sale-desktop.jpg) ·
[Transfers](tests/snapshots/transfers-desktop.jpg)
