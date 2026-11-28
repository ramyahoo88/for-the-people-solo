#!/usr/bin/env python3
"""Current scoped integration checks; never manufacture complete games."""
from datetime import datetime,timezone
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.simulation.runner import input_hashes


def main():
    directory=ROOT/'evidence/pass13';checks=[]
    suites=[
        ('administration_supply_attrition','research/pass13_root_review_assertions.py','root_review_results.json'),
        ('services_reorganization','research/pass13_services_review.py','services_review.json'),
        ('military_campaign','research/pass13_military_review.py','military_review.json'),
        ('naval_source_contracts','research/pass13_naval_review.py','naval_review.json'),
        ('board_event_components','research/pass13_board_events_review.py','board_events_review.json'),
        ('battle_response_interoperability','research/pass13_battle_response_review.py','battle_response_review.json'),
    ]
    division=ROOT/'research/pass13_division_live_review.py'
    if division.exists():suites.append(('live_division_contracts',str(division.relative_to(ROOT)),'division_live_review.json'))
    for name,script,filename in suites:
        run=subprocess.run([sys.executable,script],cwd=ROOT,text=True,capture_output=True,timeout=120)
        (directory/f'final_{name}_output.txt').write_text(run.stdout+run.stderr)
        if run.returncode:raise RuntimeError(f'{name} failed; retained actual output')
        receipt=json.loads((directory/filename).read_text())
        assert receipt.get('failures',0)==receipt.get('errors',0)==0,name
        count=next((receipt[k] for k in ('methods_run','tests_run','methods','tests','check_count') if k in receipt),None)
        assert type(count) is int and count>0,(name,'Missing actual executed method count')
        checks.append({'name':name,'method_count':count,'receipt':str((directory/filename).relative_to(ROOT)),
                       'scope':'Independent bounded contracts, except any explicitly declared source-author overlap; not games'})
    pilot=directory/'operator_pilot'
    if (pilot/'private_initial.json').exists() or (pilot/'private_initial_recovered.json').exists():
        run=subprocess.run([sys.executable,'scripts/run_operator_pilot.py','replay'],cwd=ROOT,text=True,capture_output=True,timeout=120)
        (directory/'final_operator_replay_output.txt').write_text(run.stdout+run.stderr)
        if run.returncode:raise RuntimeError('Recorded operator replay differs from current implementation')
        replay=json.loads((pilot/'replay_current.json').read_text())
        assert replay['passed'] and replay['complete_games']==replay['automated_games']==0
        checks.append({'name':'operator_current_source_exact_replay','accepted_records':replay['accepted_records_replayed'],
                       'scope':'Same recorded choices and sample, not a new game or independent rules implementation'})
        if (pilot/'private_after_024.json').exists():
            from scripts.recheck_legacy84 import verify_historical_review,validate_current_recheck
            historical=verify_historical_review()
            checks.append({'name':'retained_independent_actual_adaptive_campaign_contracts','contracts':61,
                           'frozen_review_artifact_hashes_match':True,
                           'all_nonexception_historical_source_and_fixture_hashes_match_current':True,
                           'version_bound_source_exceptions':historical['source_exceptions'],
                           'scope':'Frozen independent audit of the same84EC remains bound to original source; qualified source changes require a fresh exact-checker recheck below. No new play/game sample'})
            if historical['source_exceptions']:
                run=subprocess.run([sys.executable,'scripts/recheck_legacy84.py'],cwd=ROOT,text=True,capture_output=True,timeout=120)
                (ROOT/'evidence/pass23/legacy84_integration_output.txt').write_text(run.stdout+run.stderr)
                if run.returncode:raise RuntimeError('Exact frozen actual84 checker failed on current source; retained actual output')
                fresh=validate_current_recheck(verify_historical_review())
                checks.append({'name':'legacy84_exact_frozen_checker_current_source_recheck','contracts':61,
                               'original_checker_sha256':fresh['original_checker_sha256'],
                               'receipt':'evidence/pass23/legacy84_current_receipt.json',
                               'verification':'evidence/pass23/legacy84_recheck.json',
                               'current_source_and_fixture_hashes_match':True,
                               'isolated_recorded_replays_this_run':1,
                               'scope':'All same 61 frozen assertions and exact record24 clone replay on the current version-bound naval source. Verification repetition, not another game or independent sample'})
    receipt={'checked_utc':datetime.now(timezone.utc).isoformat(),'passed':True,
             'scope':'Current integration and independently constructed component contracts; not complete-game or strength validation',
             'checks':checks,'source_hashes':input_hashes(),'complete_games':0,'full_campaigns':0,
             'physical_playtests':0,'win_rates':None}
    (directory/'current_verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'passed':True,'scoped_groups':len(checks),'complete_games':0},indent=2))


if __name__=='__main__':main()
