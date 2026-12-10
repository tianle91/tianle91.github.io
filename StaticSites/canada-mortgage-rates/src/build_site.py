"""Build the standalone rates/costs page from committed observations and dated context."""
import json
import math
from datetime import date
from pathlib import Path
from staticsites.assets import ASSETS, script_json
from staticsites.pipeline import write_if_changed
from staticsites.theme import embed_site_theme
from fetch_data import validate_dataset

ROOT = Path(__file__).resolve().parent.parent

def validate_context(context):
    checked = date.fromisoformat(context['checked_at'])
    for name in ('policy', 'prime'):
        if date.fromisoformat(context[name]['date']) > checked:
            raise ValueError('Rate effective date is after the snapshot check')
    rates = [context['policy']['rate'], context['prime']['rate'],
             context['offer']['fixed'], context['offer']['variable']]
    if any(isinstance(r, bool) or not isinstance(r, (int, float)) or not math.isfinite(r) or not 0 <= r <= 25 for r in rates):
        raise ValueError('Invalid reviewed rate snapshot')
    if context['offer']['term_years'] != 5 or context['offer']['lender'] != 'RBC':
        raise ValueError('Reviewed offer definition changed')
    if not context['sources'] or any(not s['url'].startswith('https://') for s in context['sources']):
        raise ValueError('Rate snapshot requires HTTPS sources')
    return context

def build():
    data = validate_dataset(json.loads((ROOT/'data/series.json').read_text()))
    context = validate_context(json.loads((ROOT/'data/rate-context.json').read_text()))
    source = ROOT/'src'
    html = (source/'page.html').read_text()
    replacements = {
        '__STYLE__': (ASSETS/'plots/page.css').read_text()+(ASSETS/'plots/mortgage.css').read_text()+(source/'style.css').read_text()+(ASSETS/'plots/page-mobile.css').read_text(),
        '__DATA__':script_json(data), '__CONTEXT__':script_json(context),
        '__APP__':(source/'app.js').read_text(), '__COST_MODEL__':(source/'mortgage-costs.js').read_text(),
        '__BENCHMARK__':(source/'benchmark.js').read_text(), '__SCENARIO__':(source/'scenario.js').read_text(),
    }
    for marker,value in replacements.items(): html=html.replace(marker,value)
    target = ROOT/'output/canada-mortgage-rates.html'
    write_if_changed(target, embed_site_theme(html))
    return target

if __name__ == '__main__': print(f'Built {build()}')
