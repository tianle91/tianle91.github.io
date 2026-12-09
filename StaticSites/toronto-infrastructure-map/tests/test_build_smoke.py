"""Offline regressions for coverage, source safety and snapshot publication."""
import json
from pathlib import Path
import pytest
from build_site import render
from fetch_data import normalize, plain, safe_url, fetch_layer, publish, assign_record_ids

ROOT = Path(__file__).resolve().parent.parent

def record(**properties):
    p = {'OBJECTID':1, 'INV_OWNER':'Transportation Services', 'INV_PROJECT':'Bridge work',
         'INV_STATUS':'Active', 'INV_START_YEAR':2025, 'INV_END_YEAR':2026}
    p.update(properties)
    return {'properties':p, 'geometry':{'type':'Point','coordinates':[-79.4,43.7]}}

def test_active_is_not_assumed_under_construction():
    assert normalize(record(), 'POINT')['properties']['stage'] == 'Active — schedule unconfirmed'
    assert normalize(record(INV_STATUS='Completed'), 'POINT')['properties']['stage']=='Completed'
    p=normalize(record(CONTRACT_LIST='<table><td>Contract State</td><td>Construction</td></table>'),'POINT')['properties']
    assert p['stage']=='Construction'

def test_refresh_keeps_links_when_city_row_ids_are_reassigned():
    old = [normalize(record(OBJECTID=1, PROJ_NUM='A'), 'POINT'),
           normalize(record(OBJECTID=2, PROJ_NUM='B'), 'POINT')]
    new = [normalize(record(OBJECTID=2, PROJ_NUM='A'), 'POINT'),
           normalize(record(OBJECTID=1, PROJ_NUM='B'), 'POINT'),
           normalize(record(OBJECTID=3, PROJ_NUM='C'), 'POINT')]
    assign_record_ids(new, old)
    assert [f['properties']['id'] for f in new[:2]] == ['register-point-1', 'register-point-2']
    assert new[2]['properties']['id'] not in {'register-point-1', 'register-point-2', 'register-point-3'}
    again = [normalize(record(OBJECTID=999, PROJ_NUM='C'), 'POINT')]
    assign_record_ids(again, [])
    assert again[0]['properties']['id'] == new[2]['properties']['id']

def test_project_parts_match_geometry_and_unique_corrections_retain_links():
    import copy
    old = [normalize(record(OBJECTID=1, PROJ_NUM='A', INV_LOCATION='Road A'), 'POINT'),
           normalize(record(OBJECTID=2, PROJ_NUM='A', INV_LOCATION='Road A'), 'POINT')]
    old[1]['geometry']['coordinates'] = [-79.5, 43.7]
    new = copy.deepcopy(old[::-1])
    for f in new: f['properties']['id'] = 'temporary-city-id'
    new[1]['geometry']['coordinates'] = [-79.401, 43.701]
    assign_record_ids(new, old)
    assert [f['properties']['id'] for f in new] == ['register-point-2', 'register-point-1']
    # A subsequent refresh is byte-stable even when its source order changes.
    following = copy.deepcopy(new[::-1])
    for f in following: f['properties']['id'] = 'reassigned-city-id'
    assign_record_ids(following, new)
    assert sorted(f['properties']['id'] for f in following) == ['register-point-1', 'register-point-2']

def test_retired_ids_are_not_given_to_unrelated_or_ambiguous_replacements():
    import copy
    old = [normalize(record(OBJECTID=1, PROJ_NUM='A'), 'POINT'),
           normalize(record(OBJECTID=2, PROJ_NUM='A'), 'POINT')]
    old[1]['geometry']['coordinates'] = [-79.5, 43.7]
    new = copy.deepcopy(old)
    for i, f in enumerate(new): f['geometry']['coordinates'] = [-79.6-i/10, 43.7]
    assign_record_ids(new, old)
    assert len({f['properties']['id'] for f in new}) == 2
    assert not {f['properties']['id'] for f in new} & {'register-point-1', 'register-point-2'}
    replacement = [normalize(record(OBJECTID=1, PROJ_NUM='UNRELATED'), 'POINT')]
    assign_record_ids(replacement, old)
    assert replacement[0]['properties']['id'] != 'register-point-1'

def test_anonymous_locations_and_identical_duplicate_parts_are_safe():
    import copy
    old = [normalize(record(), 'POINT')]
    moved = copy.deepcopy(old)
    moved[0]['geometry']['coordinates'] = [-79.6, 43.7]
    assign_record_ids(moved, old)
    assert moved[0]['properties']['id'] != old[0]['properties']['id']
    changed = [normalize(record(INV_DETAIL='A different job at the same location'), 'POINT')]
    assign_record_ids(changed, old)
    assert changed[0]['properties']['id'] != old[0]['properties']['id']
    duplicate = [normalize(record(OBJECTID=i, PROJ_NUM='A'), 'POINT') for i in range(3)]
    assign_record_ids(duplicate, [])
    assert len({f['properties']['id'] for f in duplicate}) == 3
    repeated = copy.deepcopy(duplicate[::-1])
    assign_record_ids(repeated, duplicate)
    assert {f['properties']['id'] for f in repeated} == {f['properties']['id'] for f in duplicate}

def test_scope_excludes_non_city_work_and_moratoria():
    for p in [{'INV_OWNER':'Metrolinx'}, {'INV_OWNER':'Development Engineering'}, {'INV_DISPLAY_PROGRAM':'TS_Moratorium'}, {'INV_DISPLAY_PROGRAM':'TS_CIP_Study'}]:
        assert normalize(record(**p),'POINT') is None
    assert normalize(record(INV_OWNER='Parks, Forestry and Recreation '),'POINT')

def test_source_html_and_links_are_safe():
    assert plain('Street&lt;br&gt;From: A')=='Street From: A'
    assert safe_url('javascript:alert(1)')==''
    assert safe_url('www.toronto.ca/bridges')=='https://www.toronto.ca/bridges'
    assert '<script>alert(1)</script>' not in render({'features':[], 'text':'</script><script>alert(1)</script>'})

class Response:
    def __init__(self,payload): self.payload=payload
    def json(self): return self.payload

def test_all_id_batches_are_required():
    ids=list(range(1,302)); queries=[]
    def get(url,params):
        queries.append(params)
        if params.get('returnIdsOnly'): return Response({'objectIds':ids})
        return Response({'features':[record(OBJECTID=int(i)) for i in params['objectIds'].split(',')]})
    assert len(fetch_layer('POINT',get))==301
    assert len(queries)==4
    def incomplete(url,params):
        if params.get('returnIdsOnly'): return Response({'objectIds':[1,2]})
        return Response({'features':[record()]})
    with pytest.raises(ValueError,match='incomplete'): fetch_layer('POINT',incomplete)

def test_noop_refresh_preserves_bytes_and_timestamp(tmp_path):
    path=tmp_path/'snapshot.json'
    assert publish({'features':[1]},path)
    before=path.read_bytes(),path.stat().st_mtime_ns
    assert not publish({'features':[1]},path)
    assert (path.read_bytes(),path.stat().st_mtime_ns)==before

def test_committed_snapshot_and_shell():
    data=json.loads((ROOT/'data/projects.json').read_text())
    fs=data['features']; ids=[f['properties']['id'] for f in fs]
    assert len(ids)==len(set(ids))
    major=[f for f in fs if f['properties']['collection']=='major']
    assert len([f for f in major if f['properties']['id'].startswith('gardiner-')])==6
    assert len(fs)>500
    assert data['source_counts']['line']>2000
    html=render(data)
    assert html.startswith('<!DOCTYPE html') and '__PAYLOAD__' not in html
    assert '__EXPLORER' not in html and '__APP_JS__' not in html and '__LOCATION_JS__' not in html and '__VIEW_STATE_JS__' not in html
    assert 'Data sources' in html and 'Track the Gardiner' in html

def test_nearby_uses_full_line_and_polygon_geometry():
    import shutil
    import subprocess
    if not shutil.which('node'): pytest.skip('Node unavailable for geometry regression')
    script = r'''
const assert = require('node:assert/strict');
const {distance} = require(process.argv[1]);
const line={type:'LineString',coordinates:[[-79.5,43.7],[-79.3,43.7]]};
assert(distance(line,43.7,-79.4)<0.01); // midpoint is near, even with distant endpoints
assert(distance(line,43.71,-79.4)>1000);
const polygon={type:'Polygon',coordinates:[[
 [-79.5,43.6],[-79.3,43.6],[-79.3,43.8],[-79.5,43.8],[-79.5,43.6]
],[[ -79.41,43.69],[-79.39,43.69],[-79.39,43.71],[-79.41,43.71],[-79.41,43.69]]]};
assert.equal(distance(polygon,43.65,-79.4),0);
assert(distance(polygon,43.7,-79.4)>700); // a hole is not inside a work polygon
assert.equal(distance(null,43.7,-79.4),Infinity);
'''
    subprocess.run(['node','-e',script,str(ROOT/'src/nearby.js')],check=True)

def test_major_reviewed_geometry_matches_published_snapshot():
    editorial=json.loads((ROOT/'data/major-projects.json').read_text())['features']
    published={f['properties']['id']:f for f in json.loads((ROOT/'data/projects.json').read_text())['features']}
    for f in editorial:
        assert published[f['properties']['id']]['geometry']==f['geometry']
        assert published[f['properties']['id']]['properties']['reviewed_source_hash']==f['properties']['reviewed_source_hash']

def test_url_state_validation_and_roundtrip():
    import shutil
    import subprocess
    if not shutil.which('node'): pytest.skip('Node unavailable for URL-state regression')
    script=r'''
const assert=require('node:assert/strict');global.MapURL=require(process.argv[2]);const V=require(process.argv[1]);
const options={layers:['roads','water'],scopes:['all','major','register'],stages:['open','all','Construction'],owners:['','Toronto Water']};
const state=V.parse('https://example.com/map?lat=43.65&lng=-79.38&z=15&q=A%26B&layers=&radius=750&owner=Toronto+Water',options);
assert.deepEqual(state.view,{lat:43.65,lng:-79.38,z:15});assert.deepEqual(state.layers,[]);assert.equal(state.q,'A&B');assert.equal(state.radius,750);
const url=V.write('https://example.com/map?utm_source=test#anchor',state,options);
assert.equal(new URL(url).searchParams.get('utm_source'),'test');assert.equal(new URL(url).hash,'#anchor');
assert.deepEqual(V.parse(url,options),{...state,legacyProject:false});
const invalid=V.parse('https://example.com/map?lat=&lng=999&z=NaN&layers=unknown&scope=evil&owner=evil&radius=Infinity&basemap=evil',options);
assert.equal(invalid.view,null);assert.deepEqual(invalid.layers,options.layers);assert.equal(invalid.scope,'all');assert.equal(invalid.owner,'');assert.equal(invalid.radius,500);assert.equal(invalid.basemap,'0.4');
assert.equal(V.parse('https://example.com/map?project=gardiner-3',options).legacyProject,true);
assert.equal(V.parse('https://example.com/map?project=gardiner-3&scope=register',options).legacyProject,false);
assert.equal(new URL(url).searchParams.has('nearby'),false);
'''
    subprocess.run(['node','-e',script,str(ROOT/'src/view_state.js'),str(ROOT.parent/'src/staticsites/assets/maps/map_url.js')],check=True)
