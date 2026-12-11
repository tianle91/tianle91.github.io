"""Check the deployed Universal Link endpoint without following redirects."""
import argparse
import json
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.error import HTTPError, URLError

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', default='https://tianle91.com')
    args = parser.parse_args()
    opener = build_opener(NoRedirect)
    url = args.site.rstrip('/') + '/.well-known/apple-app-site-association'
    with opener.open(Request(url, headers={'User-Agent': 'WatchMyScore-Link-Verification/1.0'}), timeout=20) as response:
        if response.status != 200 or response.headers.get_content_type() != 'application/json':
            raise SystemExit('AASA must return HTTP 200 and application/json without redirects; check hosting/proxy headers.')
        association = json.load(response)
    app_ids = {app for detail in association['applinks']['details'] for app in detail['appIDs']}
    if '7H7J89R2SX.com.tchendevs.WatchMyScore' not in app_ids:
        raise SystemExit('Shipping WatchMyScore app is missing from AASA.')
    url = args.site.rstrip('/') + '/watchmyscore/join/?match=4f2a0000-0000-0000-0000-000000000001'
    with opener.open(Request(url, headers={'User-Agent': 'WatchMyScore-Link-Verification/1.0'}), timeout=20) as response:
        if response.status != 200 or b'id="open-match"' not in response.read():
            raise SystemExit('Join page is not deployed at its canonical URL.')
    print('Universal Link HTTP endpoints verified; test signed-device routing and Apple CDN propagation separately.')

if __name__ == '__main__':
    try:
        main()
    except (HTTPError, URLError) as error:
        raise SystemExit(f'Endpoint verification failed: {error}') from error
