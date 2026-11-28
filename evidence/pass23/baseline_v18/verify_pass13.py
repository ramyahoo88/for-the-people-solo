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
            review=json.loads((ROOT/'evidence/pass15/operator_review_USA005_actual.json').read_text())
            assert review['checks_passed']==61 and review['completed_games']==0,review
            for path,digest in review['source_hashes'].items():
                assert sha256((ROOT/path).read_bytes()).hexdigest()==digest,path
            frozen=json.loads((ROOT/'evidence/pass15/operator_review_verification.json').read_text())
            for path,digest in frozen['hashes'].items():
                #The reviewed commercial card image is deliberately not shipped.
                if path.endswith('.png'):continue
                assert sha256((ROOT/path).read_bytes()).hexdigest()==digest,path
            checks.append({'name':'retained_independent_actual_adaptive_campaign_contracts','contracts':61,
                           'source_and_fixture_hashes_match':True,
                           'scope':'Frozen independent audit of the same84EC; fresh full pilot replay above. No new play/game sample'})
    receipt={'checked_utc':datetime.now(timezone.utc).isoformat(),'passed':True,
             'scope':'Current integration and independently constructed component contracts; not complete-game or strength validation',
             'checks':checks,'source_hashes':input_hashes(),'complete_games':0,'full_campaigns':0,
             'physical_playtests':0,'win_rates':None}
    (directory/'current_verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'passed':True,'scoped_groups':len(checks),'complete_games':0},indent=2))


if __name__=='__main__':main()
