"""Build the standalone dashboard from committed Treasury data."""
import json

from staticsites.assets import ASSETS, script_json
from staticsites.pipeline import write_if_changed
from staticsites.theme import embed_site_theme

from fetch_data import ROOT, validate


def build():
    src = ROOT / 'src'
    data = validate(json.loads((ROOT / 'data/treasury.json').read_text()))
    plots = ASSETS / 'plots'
    style = '\n'.join(path.read_text() for path in (
        plots / 'page.css', plots / 'mortgage.css', plots / 'page-mobile.css', src / 'style.css',
    ))
    html = (src / 'page.html').read_text()
    for marker, value in {'__STYLE__': style, '__DATA__': script_json(data),
                          '__APP__': (src / 'app.js').read_text()}.items():
        html = html.replace(marker, value)
    target = ROOT / 'output/us-treasury-debt.html'
    write_if_changed(target, embed_site_theme(html))
    return target


if __name__ == '__main__':
    print(f'Built {build()}')
