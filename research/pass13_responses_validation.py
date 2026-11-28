"""Run and bind the response/Campaign/public policy author's actual suites."""
from pathlib import Path
import hashlib
import io
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    names = ['tests.simulation.test_responses', 'tests.simulation.test_campaign',
             'tests.simulation.test_response_policy']
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    output = stream.getvalue()
    print(output, end='')
    paths = ['src/simulation/responses.py', 'src/simulation/campaign.py',
             'src/simulation/response_policy.py', 'tests/simulation/test_responses.py',
             'tests/simulation/test_campaign.py', 'tests/simulation/test_response_policy.py',
             'research/pass13_responses.md', 'research/pass13_responses_validation.py',
             'src/simulation/military.py', 'src/simulation/battle.py', 'src/simulation/turns.py',
             'src/simulation/state.py', 'data/module_cards.json', 'data/dispatch_decks.json']
    receipt = {'scope': 'Author component and public-policy integration methods, not games',
        'tests_run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
        'passed': result.wasSuccessful(), 'completed_games': 0,
        'suites': names, 'source_hashes': {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}}
    folder = ROOT / 'evidence/pass13'; folder.mkdir(parents=True, exist_ok=True)
    (folder / 'responses_validation.json').write_text(json.dumps(receipt, indent=2) + '\n')
    (folder / 'responses_validation_output.txt').write_text(output)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
