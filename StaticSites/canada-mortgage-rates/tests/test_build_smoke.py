"""Offline build, page separation, history preservation and atomic publication."""
import json
from pathlib import Path
import shutil
from bs4 import BeautifulSoup
import build_site
from fetch_data import publish, validate_dataset
import pytest
ROOT=Path(__file__).resolve().parent.parent

def test_offline_rates_page_is_independent_and_deterministic(tmp_path,monkeypatch):
    shutil.copytree(ROOT/'src',tmp_path/'src');shutil.copytree(ROOT/'data',tmp_path/'data')
    monkeypatch.setattr(build_site,'ROOT',tmp_path)
    monkeypatch.setattr('requests.Session.request',lambda *a,**k:pytest.fail('Build accessed network'))
    target=build_site.build();before=target.read_bytes();mtime=target.stat().st_mtime_ns
    assert build_site.build().read_bytes()==before and target.stat().st_mtime_ns==mtime
    soup=BeautifulSoup(before,'html.parser')
    assert soup.select_one('#benchmark-chart') and not soup.select_one('#cost-chart')
    assert [o['value'] for o in soup.select('#comparison-view option')]==['growth','amounts']
    assert soup.select_one('#cost-title')  # Preserve legacy incoming bookmarks
    assert soup.select_one('#scenario-price') and soup.select_one('#scenario-payment')
    assert not soup.select('#power-sale-chart,#transfers-chart,#show-forecast')
    assert not soup.select('script[src],link[rel=stylesheet]')
    data=json.loads(soup.select_one('#dataset').string)
    assert {g['id'] for g in data['groups']}=={'benchmark','mortgage_rates'}
    assert soup.select_one('a[href*=canada-mortgage-stress]')
    assert '__DATA__' not in before.decode()

def test_noop_refresh_keeps_timestamp_and_invalid_history_cannot_publish(tmp_path):
    data=json.loads((ROOT/'data/series.json').read_text());target=tmp_path/'series.json';target.write_text(json.dumps(data))
    before=target.read_bytes();mtime=target.stat().st_mtime_ns
    assert not publish(data,target)
    assert target.read_bytes()==before and target.stat().st_mtime_ns==mtime
    data['groups'][0]['series'][0]['points'].pop(3)
    with pytest.raises(ValueError):publish(data,target)
    assert target.read_bytes()==before

@pytest.mark.parametrize('damage',['missing','nan','future_effective','different_term'])
def test_invalid_dated_context_cannot_replace_output(tmp_path,monkeypatch,damage):
    shutil.copytree(ROOT/'src',tmp_path/'src');shutil.copytree(ROOT/'data',tmp_path/'data')
    monkeypatch.setattr(build_site,'ROOT',tmp_path)
    target=build_site.build();before=target.read_bytes()
    path=tmp_path/'data/rate-context.json';context=json.loads(path.read_text())
    if damage=='missing':context.pop('checked_at')
    elif damage=='nan':context['offer']['fixed']=float('nan')
    elif damage=='future_effective':context['prime']['date']='2099-01-01'
    else:context['offer']['term_years']=3
    path.write_text(json.dumps(context))
    with pytest.raises((ValueError,KeyError)):build_site.build()
    assert target.read_bytes()==before
