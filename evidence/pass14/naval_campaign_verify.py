"""Bind all current naval author components, detecting concurrent source edits."""
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
paths = ['src/simulation/naval_actions.py', 'src/simulation/naval.py',
         'src/simulation/naval_retreat.py', 'data/simulation/naval_network.json',
         'tests/simulation/test_campaign_naval.py', 'tests/simulation/test_naval.py',
         'tests/simulation/test_naval_actions.py', 'tests/simulation/test_naval_retreat.py',
         'src/simulation/campaign.py', 'src/simulation/battle.py',
         'src/simulation/military.py', 'src/simulation/responses.py',
         'src/simulation/response_policy.py', 'src/simulation/services.py',
         'src/simulation/state.py', 'src/simulation/turns.py', 'src/simulation/supply.py']
def hashes():
    return {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}
before = hashes()
modules = ['tests.simulation.test_naval', 'tests.simulation.test_naval_actions',
           'tests.simulation.test_naval_retreat', 'tests.simulation.test_campaign_naval']
suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(m) for m in modules)
stream = StringIO()
result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
after = hashes()
changed = [p for p in paths if before[p] != after[p]]
receipt = {'scope': 'Naval author components including ordinary paid Campaign activations; not games',
           'tests': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
           'skips': len(result.skipped), 'passed': result.wasSuccessful() and not changed,
           'changed_during_run': changed, 'completed_games': 0,
           'source_hashes_before': before, 'source_hashes_after': after,
           'sources': 'Actual2014map;2024rules4.25,4.31,4.32,6.11-6.53,6.82;actualCampaign84and57/58faces'}
(ROOT / 'evidence/pass14/naval_campaign_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
(ROOT / 'evidence/pass14/naval_campaign_output.txt').write_text(stream.getvalue())
print(stream.getvalue())
print(json.dumps(receipt, indent=2))
raise SystemExit(0 if receipt['passed'] else 1)
