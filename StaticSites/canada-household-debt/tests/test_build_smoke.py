"""Verify the offline build, source periods and the refresh guardrail."""
from copy import deepcopy
import json
import shutil

from bs4 import BeautifulSoup
import pytest

from build_site import build
from fetch_data import ROOT, validate


def test_offline_build(tmp_path, monkeypatch):
    def offline(*args, **kwargs):
        raise AssertionError('Network access during a build')
    monkeypatch.setattr('requests.sessions.Session.request', offline)
    for directory in ('src', 'data'):
        shutil.copytree(ROOT / directory, tmp_path / directory)
    output = build(tmp_path)
    stamp = output.stat().st_mtime_ns
    assert build(tmp_path).stat().st_mtime_ns == stamp
    page = BeautifulSoup(output.read_text(), 'html.parser')
    assert not page.select('script[src], link[rel=stylesheet]')
    assert [panel.select_one('.chart')['id'] for panel in page.select('#chart > section')] == [
        'credit-plot', 'mortgage-plot', 'filings-plot',
    ]
    assert page.select_one('a[href*=historical_insolvency_statistics_monthly]')
    data = json.loads(page.select_one('#dataset').string)
    assert data['credit'][-1]['period'] >= '2026-04'
    assert data['writeoffs'][-1]['period'] == data['credit'][-1]['period']
    assert page.select_one('a[href*=mortgage-consumer-credit-trends-canada]')
    assert data['insolvency']['Ontario'][-1]['period'] >= '2026-10'


def test_truncated_refresh_cannot_replace_published_history():
    previous = json.loads((ROOT / 'data/credit-stress.json').read_text())
    shorter = deepcopy(previous)
    shorter['insolvency']['Ontario'].pop()
    with pytest.raises(ValueError, match='truncated'):
        validate(shorter, previous)
