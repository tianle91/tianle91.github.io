"""Monthly account counts from the CBA's residential mortgage arrears tables."""
from io import BytesIO
import re

from pypdf import PdfReader

CBA = (
    'https://cba.ca/Assets/CanadianBankersAssociation/Documents/Articles/Statistics/'
    'stat-mortgages-arrears-september-2026-en.pdf'
)
CBA_PERIOD = '2026-09'
REGIONS = ('Ontario', 'Canada')
FIRST_PERIOD = '2021-01'
COLUMNS = r'([\d,]+)\s+([\d,]+)\s+(\d+\.\d{2})%'


def parse_cba(content):
    pages = iter(PdfReader(BytesIO(content)).pages)
    summary = next(pages).extract_text(extraction_mode='layout')
    records = {name: {} for name in REGIONS}
    region = None
    for page in pages:
        layout = page.extract_text(extraction_mode='layout')
        heading = re.search(r'REGION:\s*([A-Z ]+)', layout)
        if heading:
            region = heading[1].strip().title()
        if region not in records:
            continue
        for period, total, overdue, rate in re.findall(r'(\d{4}-\d{2})\s+' + COLUMNS, layout):
            if period < FIRST_PERIOD:
                continue
            if period in records[region]:
                raise ValueError(f'Duplicate CBA observation: {region} {period}')
            records[region][period] = {
                'period': period, 'value': float(rate), 'status': 'observed',
                'accounts': int(total.replace(',', '')), 'overdue': int(overdue.replace(',', '')),
            }

    series = []
    for name, points in records.items():
        header = re.search(rf'(?m)^{name.upper()}\s+' + COLUMNS, summary)
        last = points.get(CBA_PERIOD, {})
        if not header or (last.get('accounts'), last.get('overdue'), last.get('value')) != (
            int(header[1].replace(',', '')), int(header[2].replace(',', '')), float(header[3])
        ):
            raise ValueError(f'{name} CBA history disagrees with the report summary')
        series.append({'name': name, 'points': [points[period] for period in sorted(points)]})

    group = {
        'id': 'cba', 'title': 'Bank mortgage arrears', 'unit': '%', 'frequency': 'Monthly',
        'source': 'Canadian Bankers Association', 'source_url': CBA,
        'note': 'Share of mortgages at reporting banks that are three or more months overdue.',
        'series': series,
    }
    validate_cba(group)
    return group


def validate_cba(group):
    if tuple(series['name'] for series in group['series']) != REGIONS:
        raise ValueError('Expected Ontario and Canada in CBA data')
    for series in group['series']:
        points = series['points']
        if not points or (points[0]['period'], points[-1]['period']) != (FIRST_PERIOD, CBA_PERIOD):
            raise ValueError('Incomplete CBA monthly history')
        for point in points:
            total, overdue = point['accounts'], point['overdue']
            if (type(total) is not int or type(overdue) is not int or not 0 <= overdue <= total
                    or total == 0 or point['status'] != 'observed'
                    or abs(100 * overdue / total - point['value']) > .005):
                raise ValueError(f'Invalid CBA account counts or rate: {point}')
