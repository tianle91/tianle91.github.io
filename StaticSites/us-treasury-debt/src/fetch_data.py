"""Fetch and reconcile three official Treasury Fiscal Data tables."""
from calendar import monthrange
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from math import isfinite
from pathlib import Path

import requests

from staticsites.pipeline import write_snapshot

ROOT = Path(__file__).resolve().parent.parent
API = 'https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/'
SUMMARY = 'debt/mspd/mspd_table_1'
DETAIL = 'debt/mspd/mspd_table_3_market'
OUTLAYS = 'accounting/mts/mts_table_9'
MIX_START = '2015-01'
FIRST_FISCAL_YEAR = 2015
CATEGORIES = {'Bills': 'bills', 'Floating Rate Notes': 'floating', '_': 'marketable'}
MATURITY_CLASSES = {'Bills Maturity Value': 'bills', 'Notes': 'notes', 'Bonds': 'bonds',
                    'Inflation-Protected Securities': 'tips', 'Floating Rate Notes': 'floating'}
FUNCTIONS = {'Net Interest': 'interest', 'National Defense': 'defense'}
HORIZONS = (3, 6, 12)
DAYS_PER_MONTH = Decimal("365.2425") / 12
FRN_RESET_PROXY_DAYS = Decimal("3.5")


def fetch(table, filters):
    params = {'filter': filters, 'sort': 'record_date,src_line_nbr', 'page[size]': 10000}
    response = requests.get(API + table, params=params, timeout=45)
    response.raise_for_status()
    payload = response.json()
    rows = payload['data']
    if len(rows) != payload['meta']['total-count'] or not rows:
        raise ValueError(f'Missing or incomplete {table}')
    return rows


def month_after(day, months, *, end_of_month=False):
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    last = monthrange(year, month + 1)[1]
    return date(year, month + 1, last if end_of_month else min(day.day, last))


def add_unique(row, key, value):
    if key in row:
        raise ValueError(f'Duplicate Treasury series value for {key}')
    row[key] = value


def balances(rows):
    dates = defaultdict(dict)
    for row in rows:
        kind, security = row['security_type_desc'], row['security_class_desc']
        if (kind == 'Marketable' and security in ('Bills', 'Floating Rate Notes')) or kind == 'Total Marketable':
            add_unique(dates[row['record_date']], CATEGORIES[security], float(row['debt_held_public_mil_amt']))
    return [{'date': day, **values} for day, values in sorted(dates.items())]


def maturity_totals(rows, as_of):
    securities = set()
    totals = defaultdict(Decimal)
    expected = {}
    maturity_dollar_days = Decimal(0)
    reset_dollar_days = Decimal(0)
    windows = [{category: Decimal(0) for category in MATURITY_CLASSES.values()} for _ in HORIZONS]
    for row in rows:
        if row['record_date'] != as_of.isoformat():
            raise ValueError('Maturity and debt mix dates differ')
        category = MATURITY_CLASSES.get(row['security_class1_desc'])
        if category is None:
            continue
        label, value = row['security_class2_desc'], row['outstanding_amt']
        if label.startswith('Total Unmatured') or label in ('Total Treasury TIPS', 'Total Treasury Floating Rate Notes'):
            add_unique(expected, category, Decimal(value))
        if row['maturity_date'] == 'null' or value == 'null':
            continue  # Summary rows and reopenings with no separate outstanding balance.
        maturity = date.fromisoformat(row['maturity_date'])
        if maturity <= as_of:
            raise ValueError('Unexpected matured security in schedule')
        key = (category, label)
        if key in securities:
            raise ValueError(f'Duplicate outstanding balance for {label}')
        securities.add(key)
        amount = Decimal(value)
        if not amount.is_finite() or amount <= 0:
            raise ValueError(f'Invalid outstanding balance for {label}')
        totals[category] += amount
        days_to_maturity = (maturity - as_of).days
        days_to_reset = (min(days_to_maturity, FRN_RESET_PROXY_DAYS)
                         if category == 'floating' else days_to_maturity)
        maturity_dollar_days += amount * days_to_maturity
        reset_dollar_days += amount * days_to_reset
        for months, window in zip(HORIZONS, windows, strict=True):
            if maturity <= month_after(as_of, months, end_of_month=True):
                window[category] += amount
    if set(expected) != set(MATURITY_CLASSES.values()) or any(
        abs(totals[key] - value) > Decimal('0.01') for key, value in expected.items()
    ):
        raise ValueError('Maturity balances do not reconcile to Treasury subtotals')
    maturity_windows = [
        {'months': months, 'through': month_after(as_of, months, end_of_month=True).isoformat(),
         **{key: float(value) for key, value in window.items()}}
        for months, window in zip(HORIZONS, windows, strict=True)
    ]
    month_weight = sum(totals.values()) * DAYS_PER_MONTH
    timing = {
        'as_of': as_of.isoformat(),
        'weighted_maturity_months': float(maturity_dollar_days / month_weight),
        'weighted_reset_months': float(reset_dollar_days / month_weight),
    }
    return maturity_windows, timing


def fiscal_outlays(rows):
    years = defaultdict(dict)
    for row in rows:
        year = int(row['record_fiscal_year'])
        if row['record_date'] != f'{year}-09-30':
            raise ValueError('Expected full fiscal-year outlays from September MTS')
        add_unique(years[year], FUNCTIONS[row['classification_desc']],
                   float(Decimal(row['current_fytd_rcpt_outly_amt']) / 1_000_000))
    return [{'year': year, **values} for year, values in sorted(years.items())]


def validate(data):
    mix, maturities, outlays = (data[key] for key in ('mix', 'maturities', 'outlays'))
    latest = date.fromisoformat(mix[-1]['date'])
    months = (latest.year - 2015) * 12 + latest.month
    expected_dates = [month_after(date(2015, 1, 1), i, end_of_month=True).isoformat() for i in range(months)]
    if [row['date'] for row in mix] != expected_dates:
        raise ValueError('Debt mix history must have consecutive month-end observations')
    for row in mix:
        if (any(not isfinite(row[key]) or row[key] <= 0 for key in CATEGORIES.values())
                or row['bills'] + row['floating'] >= row['marketable']):
            raise ValueError('Invalid debt category balances')
    timing = data['timing']
    if (timing['as_of'] != latest.isoformat()
            or not 0 < timing['weighted_reset_months'] <= timing['weighted_maturity_months'] <= 360):
        raise ValueError('Invalid maturity and rate-reset timing')
    if [row['months'] for row in maturities] != list(HORIZONS):
        raise ValueError('Expected all three maturity horizons')
    previous = dict.fromkeys(MATURITY_CLASSES.values(), 0)
    for row in maturities:
        if row['through'] != month_after(latest, row['months'], end_of_month=True).isoformat():
            raise ValueError('Maturity horizon date is inconsistent with the snapshot')
        if any(not 0 <= previous[key] <= row[key] <= mix[-1]['marketable'] for key in previous):
            raise ValueError('Invalid cumulative maturity balances')
        previous = {key: row[key] for key in previous}
    years = [row['year'] for row in outlays]
    if years != list(range(FIRST_FISCAL_YEAR, years[-1] + 1)):
        raise ValueError('Outlays history must have consecutive fiscal years')
    if any(not 0 < row[key] < 10_000_000 for row in outlays for key in FUNCTIONS.values()):
        raise ValueError('Invalid fiscal outlays')
    return data


def collect():
    with ThreadPoolExecutor(max_workers=2) as executor:
        debt = executor.submit(fetch, SUMMARY, f'record_date:gte:{MIX_START}-01')
        spending = executor.submit(fetch, OUTLAYS, 'record_calendar_month:eq:09,'
                                   f'record_fiscal_year:gte:{FIRST_FISCAL_YEAR},record_type_cd:eq:F,'
                                   'classification_desc:in:(Net Interest,National Defense)')
        mix = balances(debt.result())
        latest = date.fromisoformat(mix[-1]['date'])
        maturities, timing = maturity_totals(fetch(DETAIL, f'record_date:eq:{latest}'), latest)
        return validate({'mix': mix, 'maturities': maturities, 'timing': timing,
                         'outlays': fiscal_outlays(spending.result())})


if __name__ == '__main__':
    snapshot = collect()
    write_snapshot(ROOT / 'data/treasury.json', snapshot)
    print(f"Treasury debt through {snapshot['mix'][-1]['date']}, outlays through FY{snapshot['outlays'][-1]['year']}")
