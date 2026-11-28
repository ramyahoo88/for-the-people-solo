"""Fixed-action spending behavior; not game or full board strategy evidence."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from policy import PublicContext,Candidate,choose,load_dispatches
rows=[]
for d in load_dispatches():
 if d['side']!='USA':continue
 context=PublicContext('USA',(1,12),cards_left=2,opponent_cards_left=2)
 choices=[Candidate('spend-'+str(n),'FORT',n,'OC','Cincinnati',legal=True,minimum_ops=1,
       event_usefulness=2 if n==1 else 0,preserve_for_objective=n==1) for n in [1,12]]
 selected,info=choose(context,d,choices)
 rows.append({'dispatch':d['id'],'selected_card':selected.card_number,
   'same_legal_fort_result':True,'held_cancel_after':1 in (set(context.own_hand)-{selected.card_number}),
   'scope':'Conditional ordinary-land activation response only; no prediction of opponent play'})
result={'scope':'24 fixed-card-spending fixtures; not full games or independent board samples',
 'policy_sha256':hashlib.sha256((ROOT/'src/policy.py').read_bytes()).hexdigest(),
 'fixture_sha256':hashlib.sha256((ROOT/'evidence/pass03/reaction_fixture.json').read_bytes()).hexdigest(),
 'cases':rows,'retained_response_count':sum(r['held_cancel_after'] for r in rows)}
(ROOT/'evidence/pass03/reaction_baseline.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'cases':len(rows),'retained_response_count':result['retained_response_count'],'selected_cards':sorted(set(r['selected_card'] for r in rows))}))
