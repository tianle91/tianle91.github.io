"""Explicit refresh of the two official rates/benchmark inputs; build stays offline."""
from datetime import datetime, timezone
import json
from pathlib import Path
from benchmark_data import collect_benchmark, validate_comparison_group, months
from staticsites.pipeline import write_if_changed
from staticsites.sources import get_response

ROOT = Path(__file__).resolve().parent.parent

def validate_dataset(data):
    groups = data['groups']
    if sorted(g['id'] for g in groups) != ['benchmark', 'mortgage_rates']:
        raise ValueError('Expected benchmark/rate groups only')
    for group in groups:
        try:
            validate_comparison_group(group)
            points = group['series'][0]['points']
            if [p['period'] for p in points] != months(points[0]['period'], points[-1]['period']):
                raise ValueError('Missing or duplicate months')
        except (KeyError, ValueError, TypeError) as error:
            raise ValueError(f'Invalid benchmark/rate group: {error}') from error
    overlap = set(p['period'] for p in groups[0]['series'][0]['points']) & set(p['period'] for p in groups[1]['series'][0]['points'])
    if len(overlap) < 2:
        raise ValueError('Insufficient shared monthly history')
    return data

def publish(data, target):
    validate_dataset(data)
    previous = json.loads(target.read_text()) if target.exists() else {}
    substantive = {k:v for k,v in data.items() if k != 'retrieved_at'}
    if {k:v for k,v in previous.items() if k != 'retrieved_at'} == substantive:
        return False
    payload = {**substantive, 'retrieved_at':datetime.now(timezone.utc).isoformat(timespec='seconds')}
    return write_if_changed(target, json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False)+'\n')

def main():
    groups = collect_benchmark(get_response)
    data = {'schema_version':1, 'groups':groups, 'sources':[{'name':g['source'],'url':g['source_url']} for g in groups]}
    print('Updated series.json' if publish(data, ROOT/'data/series.json') else 'Sources unchanged; preserved series.json')

if __name__ == '__main__': main()
