"""Reproduce the live Division author components and bind actual dependencies."""
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
stream = StringIO()
suite = unittest.defaultTestLoader.loadTestsFromName('tests.simulation.test_division_live')
result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
paths = ['src/simulation/division_live.py', 'tests/simulation/test_division_live.py',
         'src/simulation/military.py', 'src/simulation/battle.py',
         'src/simulation/responses.py', 'src/simulation/response_policy.py',
         'src/simulation/division_move.py', 'src/simulation/services.py',
         'src/simulation/naval.py', 'src/simulation/state.py',
         'src/simulation/turns.py', 'src/simulation/graph.py']
receipt = {'scope': 'Live Division author component tests; no games or strength evidence',
           'tests': result.testsRun, 'failures': len(result.failures),
           'errors': len(result.errors), 'skips': len(result.skipped),
           'passed': result.wasSuccessful(), 'completed_games': 0,
           'source_hashes': {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in paths},
           'sources': '2024 sections5.11-5.15,5.29,5.34,5.41-5.44,5.7-5.9,6.24-6.26; existing exact reviewed map records'}
(ROOT / 'evidence/pass13/division_live_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
(ROOT / 'evidence/pass13/division_live_output.txt').write_text(stream.getvalue())
print(stream.getvalue())
print(json.dumps(receipt, indent=2))
raise SystemExit(0 if result.wasSuccessful() else 1)
