"""Build an offline household credit stress dashboard from committed data."""
from html import escape
import json

from staticsites.assets import ASSETS, script_json
from staticsites.pipeline import write_if_changed
from staticsites.theme import embed_site_theme

from fetch_data import ROOT, validate


def build(root=ROOT):
    source = root / 'src'
    plots = ASSETS / 'plots'
    data = validate(json.loads((root / 'data/credit-stress.json').read_text()))
    style = '\n'.join(path.read_text() for path in (
        plots / 'page.css', plots / 'mortgage.css', plots / 'page-mobile.css', source / 'style.css',
    ))
    html = (source / 'page.html').read_text()
    for marker, value in {
        '__STYLE__': style, '__DATA__': script_json(data), '__APP__': (source / 'app.js').read_text(),
        '__CMHC_WORKBOOK__': escape(data['cmhc_workbook'], quote=True),
        '__OSB_WORKBOOK__': escape(data['osb_workbook'], quote=True),
        '__PULLED__': escape(data['retrieved_at'][:10]),
    }.items():
        html = html.replace(marker,value)
    output = root / 'output/canada-household-debt.html'
    write_if_changed(output,embed_site_theme(html))
    return output


if __name__ == '__main__':
    print(f'Built {build()}')
