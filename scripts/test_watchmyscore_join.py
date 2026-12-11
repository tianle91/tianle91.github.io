"""The static page and app must agree on host, paths and shipping identity."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]

class WatchMyScoreJoinTests(unittest.TestCase):
    def test_association_is_static_json_and_scoped_to_match_links(self):
        data = json.loads((ROOT / '.well-known/apple-app-site-association').read_text())
        details = data['applinks']['details']
        self.assertEqual(details[0]['appIDs'], ['7H7J89R2SX.com.tchendevs.WatchMyScore'])
        self.assertEqual({x['/'] for x in details[0]['components']}, {'/watchmyscore/join', '/watchmyscore/join/'})
        self.assertIn('  - .well-known', (ROOT / '_config.yml').read_text())

    def test_invitation_parser_rejects_ambiguous_and_injected_values(self):
        script = ROOT / 'assets/js/watchmyscore-join.js'
        program = """
const assert = require('node:assert/strict');
const {invitationFromSearch: parse} = require(process.argv[1]);
const id='4F2A0000-0000-0000-0000-000000000001';
const match=parse('?match='+id);
assert.equal(match.code,'4F2A');
assert.equal(match.appURL,'watchmyscore://join?match='+id.toLowerCase());
for (const value of ['', '?match=4F2A', '?match='+id+'&match='+id, '?match=%3Cscript%3E', '?match='+id+'extra']) assert.equal(parse(value),null);
"""
        subprocess.run(['node', '-e', program, str(script)], check=True)

    def test_fallback_is_explicit_and_explains_rescanning(self):
        page = (ROOT / 'watchmyscore/join/index.html').read_text()
        self.assertIn('id6781288253', page)
        self.assertIn('Scan the match QR code again', page)
        self.assertNotIn('http-equiv="refresh"', page)
        script = (ROOT / 'assets/js/watchmyscore-join.js').read_text()
        self.assertNotIn('location.replace', script)
        self.assertNotIn('innerHTML', script)
