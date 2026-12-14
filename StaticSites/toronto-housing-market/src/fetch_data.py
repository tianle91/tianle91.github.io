"""Read monthly TRREB Market Watch tables into a reproducible snapshot."""
import argparse
import calendar
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from io import BytesIO
from pathlib import Path
import re

from bs4 import BeautifulSoup
from pypdf import PdfReader
import requests
from staticsites.pipeline import write_snapshot

ROOT = Path(__file__).resolve().parent.parent
MARKET = 'https://trreb.ca/market-data/market-watch/'
PDF = 'https://trreb.ca/wp-content/files/market-stats/market-watch/mw{}.pdf'
SEGMENTS = ('all', 'gta-condos', 'city-condos', 'c07-condos')
METRICS = ('sales', 'average_price', 'median_price', 'new', 'active', 'sale_to_list', 'ldom')


def months_through(end):
    index = end.year * 12 + end.month - 1
    return [date(i // 12, i % 12 + 1, 1) for i in range(index - 23, index + 1)]


def fields(lines, label, width):
    pattern = re.compile(re.escape(label) + r'\s+([\d,$%. ]+)')
    matches = set()
    for line in lines:
        match = pattern.fullmatch(' '.join(line.replace('Abc', '').split()))
        if match and len(tokens := match[1].split()) == width:
            matches.add(tuple(tokens))
    if len(matches) != 1:
        raise ValueError(f'Expected one {label} row, got {len(matches)}')
    return matches.pop()


def city_fields(page, layout, plain, gta):
    try:
        return fields(plain + layout, 'City of Toronto', 8)
    except ValueError:
        # Some older reports share a text baseline for the first two rows.
        # Their PDF content stream alternates GTA and city for every cell.
        entries = []

        def visit(text, cm, tm, _font, _size):
            if text.strip():
                entries.append((' '.join(text.split()), cm[5] + tm[5]))

        page.extract_text(visitor_text=visit)
        baseline = next(y for label, y in entries if label == 'City of Toronto')
        cells = [label for label, y in entries if abs(y - baseline) < 0.1]
        if cells[:2] != ['All TRREB Areas', 'City of Toronto'] or tuple(cells[2::2]) != gta or len(cells) != 18:
            raise ValueError('Unexpected city/GTA condo row layout')
        return cells[3::2]


def metrics(row, housing=False):
    columns = [0, 2, 3, 4, 6, 8, 9] if housing else [0, 2, 3, 4, 5, 6, 7]
    return {key: int(row[index].translate(str.maketrans('', '', '$,%')))
            for key, index in zip(METRICS, columns, strict=True)}


def parse_report(raw, month):
    pdf = PdfReader(BytesIO(raw))
    all_page, condo_page = pdf.pages[2], pdf.pages[15]
    all_layout = all_page.extract_text(extraction_mode='layout')
    condo_layout = condo_page.extract_text(extraction_mode='layout')
    label = f'{calendar.month_name[month.month]} {month.year}'
    for layout, title in [(all_layout, 'all home types,'), (condo_layout, 'condo apartment,')]:
        if f'{title} {label}'.lower() not in ' '.join(layout.split()).lower():
            raise ValueError(f'Unexpected table for {label}: {title}')
    condos = condo_layout.splitlines()
    condo_plain = condo_page.extract_text().splitlines()
    gta = fields(condo_plain + condos, 'All TRREB Areas', 8)
    return {
        'all': metrics(fields(all_page.extract_text().splitlines() + all_layout.splitlines(),
                              'All TRREB Areas', 11), housing=True),
        'gta-condos': metrics(gta),
        'city-condos': metrics(city_fields(condo_page, condos, condo_plain, gta)),
        'c07-condos': metrics(fields(condo_plain + condos, 'Toronto C07', 8)),
    }


def validate(data):
    reports = data['reports']
    last = date.fromisoformat(reports[-1]['month'] + '-01')
    if [r['month'] for r in reports] != [d.strftime('%Y-%m') for d in months_through(last)]:
        raise ValueError('Expected 24 consecutive monthly reports')
    for report in reports:
        if tuple(report['segments']) != SEGMENTS:
            raise ValueError('Unexpected segment list')
        previous = None
        for row in report['segments'].values():
            if tuple(row) != METRICS or any(type(n) is not int or n < 0 for n in row.values()):
                raise ValueError('Unexpected market metrics')
            if previous and any(row[k] > previous[k] for k in ('sales', 'new', 'active')):
                raise ValueError('Submarket exceeds its parent market')
            previous = row
    return data


def collect(end, pdf_dir=None):
    def load(month):
        code = month.strftime('%y%m')
        url = PDF.format(code)
        try:
            if pdf_dir:
                raw = (pdf_dir / (code + '.pdf')).read_bytes()
            else:
                response = requests.get(url, timeout=45)
                response.raise_for_status()
                raw = response.content
            return {'month': month.strftime('%Y-%m'), 'source': url,
                    'segments': parse_report(raw, month)}
        except Exception as exc:
            raise ValueError(f'{url}: {exc}') from exc
    with ThreadPoolExecutor(max_workers=4) as executor:
        return validate({'reports': list(executor.map(load, months_through(end)))})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--end', help='Last released month in YYYY-MM format')
    parser.add_argument('--pdf-dir', type=Path, help='Use locally downloaded source PDFs')
    args = parser.parse_args()
    if args.end:
        end = date.fromisoformat(args.end + '-01')
    else:
        response = requests.get(MARKET, timeout=45)
        response.raise_for_status()
        links = BeautifulSoup(response.text, 'html.parser').find_all('a', href=True)
        reports = {match[1] for link in links
                   if ' '.join(link.stripped_strings).casefold() == 'gta market watch report'
                   if (match := re.search(r'/mw(\d{4})\.pdf(?:[?#].*)?$', link['href']))}
        if len(reports) != 1:
            raise ValueError('Could not identify the current GTA Market Watch report')
        code = reports.pop()
        end = date(2000 + int(code[:2]), int(code[2:]), 1)
    data = collect(end, args.pdf_dir)
    write_snapshot(ROOT / 'data/market.json', data)
    print(f"Validated {len(data['reports'])} TRREB reports through {end:%Y-%m}")
