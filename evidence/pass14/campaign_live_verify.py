"""Run only authored live Campaign component contracts; no games."""
from pathlib import Path
import argparse
import contextlib
import hashlib
import io
import json
import sys
import unittest
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT))
PATHS = (
    'src/simulation/campaign_live.py','tests/simulation/test_campaign_live.py',
    'src/simulation/campaign.py','src/simulation/military.py',
    'src/simulation/division_live.py','src/simulation/naval_actions.py',
    'tests/simulation/test_campaign.py','evidence/pass14/campaign_face_read.json',
    'src/simulation/response_policy.py','src/simulation/responses.py',
    'src/simulation/services.py','src/simulation/battle.py',
    'src/simulation/controller.py','src/simulation/state.py',
    'src/simulation/turns.py','src/simulation/graph.py',
    'src/simulation/naval.py','src/simulation/supply.py',
    'src/simulation/naval_retreat.py','data/module_cards.json',
    'data/dispatch_decks.json','data/simulation/map_east.json',
    'data/simulation/map_center.json','data/simulation/map_west.json',
    'evidence/pass14/campaign_live_verify.py',
)
def hashes():
    return {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in PATHS}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--label',default='current')
    args=parser.parse_args()
    if not args.label.replace('_','').isalnum():
        raise ValueError('Alphanumeric run labels only')
    before=hashes(); started=datetime.now(timezone.utc).isoformat()
    authored=unittest.defaultTestLoader.loadTestsFromName('simulation.test_campaign_live')
    original=unittest.defaultTestLoader.loadTestsFromName('simulation.test_campaign')
    counts={'new_live_campaign_methods':authored.countTestCases(),
            'unchanged_original_campaign_methods':original.countTestCases()}
    suite=unittest.TestSuite((authored,original))
    output=io.StringIO()
    result=unittest.TextTestRunner(stream=output,verbosity=2).run(suite)
    after=hashes()
    receipt={'scope':'Authored controlled mixed Campaign tests plus unchanged original Campaign contracts; not games or a complete Campaign policy',
        'started_utc':started,'finished_utc':datetime.now(timezone.utc).isoformat(),
        'tests_run':result.testsRun,'method_groups':counts,'failures':len(result.failures),'errors':len(result.errors),
        'skipped':len(result.skipped),'passed':result.wasSuccessful() and before==after,
        'source_stable':before==after,'source_hashes':after,'before_source_hashes':before,
        'completed_games':0,'completed_campaigns':0,'physical_playtests':0,
        'limits':['Constructed positions do not establish a complete legal history or game.',
                  'Selected adaptive land execution does not generate full paper-bot policy.',
                  'Explicit battle-LOC fixture isolates component arithmetic; no broad negative LOC proof.']}
    base=ROOT/'evidence/pass14'/('campaign_live_'+args.label)
    base.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n')
    base.with_suffix('.txt').write_text(output.getvalue())
    print(output.getvalue(),end='')
    print(json.dumps({k:v for k,v in receipt.items() if k not in {'source_hashes','before_source_hashes'}},indent=2))
    return 0 if receipt['passed'] else 1
if __name__=='__main__':
    raise SystemExit(main())
