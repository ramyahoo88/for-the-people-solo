"""Paired exhaustive ranking fixtures; not game or strategy strength trials."""
from pathlib import Path
from dataclasses import replace
import sys,importlib.util,json,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import policy
spec=importlib.util.spec_from_file_location('prior_policy',ROOT/'evidence/pass01/policy_before.py')
prior=importlib.util.module_from_spec(spec);sys.modules[spec.name]=prior;spec.loader.exec_module(prior)
cards=policy.load_cards();rows=[]
for d in policy.load_dispatches():
 n=1 if d['side']=='USA' else 15
 for label,ttl,meaningful in [('live_objective',1,True),('expired_objective',0,True),('useless_objective',1,False)]:
  ctx=policy.PublicContext(side=d['side'],own_hand=(n,),cards_left=1,objective='Nashville',objective_plays_remaining=ttl)
  useful=policy.Candidate('useful','POLITICS',n,'OC','Grafton',legal=True)
  idle=policy.Candidate('idle','MANEUVER',n,'OC','Nashville',legal=True,meaningful=False)
  discard=policy.Candidate('discard','POLITICS',n,'DISCARD','Nashville',legal=True,meaningful=False)
  options=[useful,discard] if meaningful else [useful,idle,discard]
  a,_=prior.choose(ctx,d,options,cards);b,_=policy.choose(ctx,d,options,cards)
  rows.append(dict(dispatch=d['id'],fixture=label,expected='useful',before=a.id,after=b.id))
report={'scope':'144 paired externally legal candidate-ranking fixtures; no board generation, full games, random trials or win-rate inference',
 'source_before':hashlib.sha256((ROOT/'evidence/pass01/policy_before.py').read_bytes()).hexdigest(),
 'source_after':hashlib.sha256((ROOT/'src/policy.py').read_bytes()).hexdigest(),
 'before_pass':sum(r['before']==r['expected'] for r in rows),'after_pass':sum(r['after']==r['expected'] for r in rows),'total':len(rows),'cases':rows}
assert report['after_pass']==len(rows)
(ROOT/'evidence/pass01/discard_paired_results.json').write_text(json.dumps(report,indent=2)+'\n')
print({k:v for k,v in report.items() if k!='cases'})
