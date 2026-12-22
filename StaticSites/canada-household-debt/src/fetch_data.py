"""Refresh Statistics Canada and OSB histories before publishing one snapshot."""
import calendar
import csv
from datetime import datetime
from io import BytesIO, TextIOWrapper
from pathlib import Path
import re
from zipfile import ZipFile

from openpyxl import load_workbook
import requests

from staticsites.pipeline import write_snapshot

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / 'data/debt.json'
STATCAN = 'https://www150.statcan.gc.ca/n1/tbl/csv/{}-eng.zip'
OSB_ID = '746709f1-c729-44a1-ba84-7be5eadd3664'
OSB_API = f'https://open.canada.ca/data/api/3/action/package_show?id={OSB_ID}'
FIRST = '2000-01'
DEBT = {
    'v1038036698': ('income_ratio', 'Credit market debt to disposable income', 'units'),
    'v1038036700': ('total', 'Credit market debt - national balance sheet', 'millions'),
    'v1038036701': ('consumer', 'Consumer credit - national balance sheet', 'millions'),
    'v1038036702': ('other', 'Non-mortgage loans - national balance sheet', 'millions'),
    'v1038036703': ('mortgages', 'Mortgages - national balance sheet', 'millions'),
}
FILINGS = {
    'Consumer Insolvencies': 'total',
    'Consumer Bankruptcies': 'bankruptcies',
    'Consumer Proposals': 'proposals',
}
REGIONS = ('Canada', 'Ontario')


def rows(content, table):
    with ZipFile(BytesIO(content)) as archive, archive.open(f'{table}.csv') as stream:
        yield from csv.DictReader(TextIOWrapper(stream, encoding='utf-8-sig'))


def record_value(data, period, key, value):
    row = data.setdefault(period, {'period': period})
    if key in row:
        raise ValueError(f'Duplicate value for {period} {key}')
    row[key] = value


def parse_debt(content):
    debt = {}
    for row in rows(content, '38100238'):
        period = row['REF_DATE']
        if row['GEO'] != 'Canada' or period < FIRST or row['VECTOR'] not in DEBT:
            continue
        key, category, scale = DEBT[row['VECTOR']]
        if row['Categories'] != category or row['SCALAR_FACTOR'] != scale:
            raise ValueError(f'Statistics Canada debt series changed: {category}')
        value = float(row['VALUE']) if key == 'income_ratio' else int(row['VALUE'])
        record_value(debt, period, key, value)
    return [debt[period] for period in sorted(debt)]


def parse_labour(content):
    rates = {}
    dimensions = {
        'Labour force characteristics': 'Unemployment rate', 'Gender': 'Total - Gender',
        'Age group': '15 years and over', 'Statistics': 'Estimate',
        'Data type': 'Seasonally adjusted', 'UOM': 'Percent', 'SCALAR_FACTOR': 'units',
    }
    for row in rows(content, '14100287'):
        region, period = row['GEO'], row['REF_DATE']
        if region in REGIONS and period >= FIRST and all(row[k] == v for k, v in dimensions.items()):
            record_value(rates, period, region, float(row['VALUE']))
    return [rates[period] for period in sorted(rates)]


def month_label(value):
    if isinstance(value, datetime):
        return value.strftime('%Y-%m')
    match = re.fullmatch(r'([A-Z][a-z]{2})(?:/\S+)?\.?\s+(\d{4})', value.strip())
    if not match:
        raise ValueError(f'Unexpected OSB month: {value!r}')
    return f'{match[2]}-{list(calendar.month_abbr).index(match[1]):02}'


def parse_osb(content):
    with BytesIO(content) as stream:
        workbook = load_workbook(stream, read_only=True, data_only=True)
        try:
            source = iter(workbook['Monthly_mensuels'].values)
            periods = [month_label(value) for value in next(source)[2:] if value is not None]
            selected = {name: {} for name in REGIONS}
            region = None
            for geography, label, *values in source:
                if geography:
                    region = geography.split('/')[0].strip()
                key = FILINGS.get((label or '').split('/')[0].strip())
                if region not in selected or not key:
                    continue
                for period, value in zip(periods, values, strict=True):
                    if period >= FIRST:
                        record_value(selected[region], period, key, value)
            return {region: [records[period] for period in sorted(records)]
                    for region, records in selected.items()}
        finally:
            workbook.close()


def validate_periods(records, step, earliest_end, prior_end=''):
    periods = [row['period'] for row in records]
    if not periods or periods[0] != FIRST or periods[-1] < max(earliest_end, prior_end):
        raise ValueError('Missing or truncated history')
    ordinals = []
    for period in periods:
        date = datetime.strptime(period, '%Y-%m')
        if date.strftime('%Y-%m') != period:
            raise ValueError(f'Malformed reference period {period}')
        ordinals.append(date.year * 12 + date.month)
    if any(b-a != step for a, b in zip(ordinals, ordinals[1:])):
        raise ValueError('Unsorted, duplicate or missing periods')


def validate(data, previous=None):
    previous = previous or {}
    end = lambda records: records[-1]['period'] if records else ''
    validate_periods(data['debt'], 3, '2026-07', end(previous.get('debt')))
    for row in data['debt']:
        if (not all(0 < row[key] < 1e8 for key in ('total', 'mortgages', 'consumer', 'other'))
                or abs(row['total'] - sum(row[key] for key in ('mortgages', 'consumer', 'other'))) > 2
                or not 0 < row['income_ratio'] < 1000):
            raise ValueError(f'Invalid Statistics Canada household debt totals: {row}')
    for region in REGIONS:
        records = data['insolvency'][region]
        validate_periods(records, 1, '2026-10', end(previous.get('insolvency', {}).get(region)))
        for row in records:
            if (not all(type(row[k]) is int and row[k] >= 0 for k in FILINGS.values())
                    or row['total'] != row['bankruptcies'] + row['proposals']):
                raise ValueError(f'Invalid {region} consumer filings: {row}')
    if end(data['insolvency']['Canada']) != end(data['insolvency']['Ontario']):
        raise ValueError('Insolvency reporting periods differ')
    validate_periods(data['labour'], 1, '2026-11', end(previous.get('labour')))
    if any(not 0 <= row[name] <= 100 for row in data['labour'] for name in REGIONS):
        raise ValueError('Invalid unemployment rate')
    return data


def collect(get):
    catalogue = get(OSB_API).json()
    editions = [resource['url'] for resource in catalogue['result']['resources']
                if resource['format'].upper() == 'XLSX']
    if not catalogue['success'] or len(editions) != 1:
        raise ValueError('Expected a single historical OSB workbook')
    workbook_url = editions[0]
    return {
        'debt': parse_debt(get(STATCAN.format('38100238')).content),
        'insolvency': parse_osb(get(workbook_url).content),
        'labour': parse_labour(get(STATCAN.format('14100287')).content),
        'osb_workbook': workbook_url,
    }


def main():
    import json

    def get(url):
        print(f'Fetching {url}', flush=True)
        response = requests.get(url, timeout=(15, 120))
        response.raise_for_status()
        return response

    previous = json.loads(TARGET.read_text()) if TARGET.exists() else {}
    data = validate(collect(get), previous)
    print('Updated data/debt.json' if write_snapshot(TARGET, data) else 'Data unchanged')


if __name__ == '__main__':
    main()
