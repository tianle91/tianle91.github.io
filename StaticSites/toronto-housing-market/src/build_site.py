"""Build the market dashboard from committed data."""
import json
from pathlib import Path

from staticsites.assets import ASSETS, script_json
from staticsites.pipeline import write_if_changed
from staticsites.theme import embed_site_theme

from fetch_data import ROOT, validate

def build(root: Path = ROOT):
    src = root / 'src'
    data = validate(json.loads((root / 'data/market.json').read_text()))
    plots = ASSETS / 'plots'
    style = ''.join(path.read_text() for path in (
        plots / 'page.css', plots / 'mortgage.css', plots / 'page-mobile.css', src / 'style.css',
    ))
    html = (src / 'page.html').read_text()
    for marker, value in {'__STYLE__': style, '__DATA__': script_json(data),
                          '__APP__': (src / 'app.js').read_text()}.items():
        html = html.replace(marker, value)
    target = root / 'output/toronto-housing-market.html'
    write_if_changed(target, embed_site_theme(html))
    return target

if __name__ == '__main__':
    print(f'Built {build()}')
