"""Verify reported totals and reject a mismatched maturity snapshot."""
import json

from bs4 import BeautifulSoup
import pytest

from build_site import build
from fetch_data import ROOT, validate


def test_build_embeds_reported_observations():
    soup = BeautifulSoup(build().read_text(), 'html.parser')
    data = json.loads(soup.select_one('#debt-data').string)
    november = next(row for row in data['mix'] if row['date'] == '2026-11-30')
    assert round(november['bills']) == 7_608_236
    assert round(november['floating']) == 682_718
    assert round(november['marketable']) == 32_477_211
    fy2026 = next(row for row in data['outlays'] if row['year'] == 2026)
    assert round(fy2026['interest']) == 1_051_754
    assert round(fy2026['defense']) == 965_160
    assert not soup.select('script[src],link[rel=stylesheet]')


def test_validation_rejects_misaligned_maturity_horizon():
    data = json.loads((ROOT / 'data/treasury.json').read_text())
    data['maturities'][0]['through'] = '2000-01-31'
    with pytest.raises(ValueError, match='horizon date'):
        validate(data)
