"""Check that report vintages and key district observations survive the build."""
import json

from bs4 import BeautifulSoup
import pytest

from build_site import ROOT, build
from fetch_data import validate


def test_build_keeps_verified_report_rows():
    html = BeautifulSoup(build().read_text(), 'html.parser')
    data = json.loads(html.select_one('#market-data').string)
    reports = {report['month']: report['segments'] for report in data['reports']}
    january = reports['2025-01']
    assert [january['all'][key] for key in ('sales', 'new', 'active', 'ldom')] == [3847, 12392, 17157, 37]
    assert [january['city-condos'][key] for key in ('sales', 'new', 'active')] == [747, 2972, 4540]
    november = reports['2026-11']['c07-condos']
    assert [november[key] for key in ('sales', 'new', 'active', 'ldom')] == [27, 59, 147, 47]
    assert not html.select('script[src], link[rel=stylesheet]')


def test_missing_month_fails_validation():
    data = json.loads((ROOT / 'data/market.json').read_text())
    del data['reports'][10]
    with pytest.raises(ValueError, match='consecutive'):
        validate(data)
