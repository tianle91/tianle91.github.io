"""Refresh CMHC credit performance and OSB insolvency histories."""
import calendar
from datetime import datetime
from io import BytesIO
from pathlib import Path
import re

from openpyxl import load_workbook
import requests

from staticsites.pipeline import write_snapshot

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / 'data/credit-stress.json'
CMHC_WORKBOOK = (
    'https://assets.cmhc-schl.gc.ca/sites/cmhc/professional/housing-markets-data-and-research/'
    'housing-data-tables/mortgage-debt/mortgage-consumer-credit-trends/2026/'
    'mortgage-consumer-credit-trends-canada-2026-q2-en.xlsx?rev=0e8bf2cc-3b1b-468c-8cd6-3599bba42e3b'
)
OSB_ID = '746709f1-c729-44a1-ba84-7be5eadd3664'
OSB_API = f'https://open.canada.ca/data/api/3/action/package_show?id={OSB_ID}'
FIRST = '2000-01'
CREDIT_HEADERS = ('Date', 'Mortgage', 'HELOC', 'Credit card', 'Auto', 'LOC')
CREDIT_KEYS = ('mortgage', 'heloc', 'card', 'auto', 'loc')
WRITEOFF_HEADER = 'Share of mortgage rated as write-offs (right axis)'
FILINGS = {
    'Consumer Insolvencies': 'total',
    'Consumer Bankruptcies': 'bankruptcies',
    'Consumer Proposals': 'proposals',
}
REGIONS = ('Canada', 'Ontario')


def record_value(data, period, key, value):
    row = data.setdefault(period, {'period': period})
    if key in row:
        raise ValueError(f'Duplicate value for {period} {key}')
    row[key] = value


def quarterly_rows(rows):
    previous = None
    for label, *values in rows:
        if label is None or (isinstance(label, str) and label.startswith(('Source:', '©'))):
            continue
        match = re.fullmatch(r'(\d{4})?Q([1-4])', str(label).strip())
        if not match:
            raise ValueError(f'Unexpected CMHC quarter: {label!r}')
        if match[1]:
            year = int(match[1])
        elif previous is not None:
            year = (previous + 1) // 4
        else:
            raise ValueError('Missing opening year in CMHC data')
        quarter = int(match[2])
        ordinal = year * 4 + quarter - 1
        if previous is not None and ordinal != previous + 1:
            raise ValueError(f'Nonconsecutive CMHC quarter: {label}')
        previous = ordinal
        yield f'{year}-{1 + (quarter - 1) * 3:02}', values


def parse_cmhc(content):
    workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
    try:
        toc = list(workbook['TABLE OF CONTENTS'].iter_rows(max_row=5, values_only=True))
        edition = next((match for row in toc for cell in row
                        if (match := re.fullmatch(r'Canada - (\d{4}) Q([1-4])', str(cell).strip()))), None)
        if not edition:
            raise ValueError('Expected CMHC national workbook')
        credit = workbook['DATA_7'].values
        writeoffs = workbook['DATA_5'].values
        title, *_ = next(credit)
        next(credit)
        next(writeoffs)
        next(writeoffs)
        if (not title.startswith('Data 7: Delinquency rates, by type of credit.')
                or '90 days or more past due' not in title
                or next(credit)[:6] != CREDIT_HEADERS
                or next(writeoffs)[2] != WRITEOFF_HEADER):
            raise ValueError('CMHC credit performance definitions changed')
        credit_rows = [{'period': period, **dict(zip(CREDIT_KEYS, values[:5], strict=True))}
                       for period, values in quarterly_rows(credit)]
        writeoff_rows = [{'period': period, 'writeoff': values[1]}
                         for period, values in quarterly_rows(writeoffs)]
        last = f'{edition[1]}-{1 + (int(edition[2]) - 1) * 3:02}'
        if any(not rows or rows[-1]['period'] != last for rows in (credit_rows, writeoff_rows)):
            raise ValueError(f'CMHC workbook history must reach its reference quarter: {last}')
        return credit_rows, writeoff_rows
    finally:
        workbook.close()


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


def validate_periods(records, step, earliest_end, prior_end='', start=None):
    periods = [row['period'] for row in records]
    if not periods or (start and periods[0] != start) or periods[-1] < max(earliest_end, prior_end):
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
    credit, writeoffs = data['credit'], data['writeoffs']
    for key, records, fields in (('credit', credit, CREDIT_KEYS), ('writeoffs', writeoffs, ('writeoff',))):
        validate_periods(records, 3, '2026-04', end(previous.get(key)))
        if len(records) < 16 or any(
            type(row[field]) not in (int, float) or not 0 <= row[field] <= 100
            for row in records for field in fields
        ):
            raise ValueError(f'Invalid or incomplete CMHC series: {key}')
    if [row['period'] for row in credit] != [row['period'] for row in writeoffs]:
        raise ValueError('CMHC credit and write-off periods differ')
    for region in REGIONS:
        records = data['insolvency'][region]
        validate_periods(records, 1, '2026-10', end(previous.get('insolvency', {}).get(region)), start=FIRST)
        for row in records:
            if (not all(type(row[k]) is int and row[k] >= 0 for k in FILINGS.values())
                    or row['total'] != row['bankruptcies'] + row['proposals']):
                raise ValueError(f'Invalid {region} consumer filings: {row}')
    if end(data['insolvency']['Canada']) != end(data['insolvency']['Ontario']):
        raise ValueError('Insolvency reporting periods differ')
    return data


def collect(get):
    catalogue = get(OSB_API).json()
    editions = [resource['url'] for resource in catalogue['result']['resources']
                if resource['format'].upper() == 'XLSX']
    if not catalogue['success'] or len(editions) != 1:
        raise ValueError('Expected a single historical OSB workbook')
    workbook_url = editions[0]
    credit, writeoffs = parse_cmhc(get(CMHC_WORKBOOK).content)
    return {
        'credit': credit,
        'writeoffs': writeoffs,
        'cmhc_workbook': CMHC_WORKBOOK,
        'insolvency': parse_osb(get(workbook_url).content),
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
    print('Updated data/credit-stress.json' if write_snapshot(TARGET, data) else 'Data unchanged')


if __name__ == '__main__':
    main()
