"""Independent paired policy-contract cases; no board engine or win rates."""
from pathlib import Path
import importlib.util,sys,json,hashlib
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
import policy as current
spec=importlib.util.spec_from_file_location('reaction_baseline_policy',ROOT/'evidence/pass03/policy_before.py')
before=importlib.util.module_from_spec(spec);sys.modules[spec.name]=before;spec.loader.exec_module(before)
cards=current.load_cards();rows=[]
fixtures=['material_same_payment','no_public_threat','different_effect','only_payment','urgent_defense','downgraded_expiry']
for dispatch in current.load_dispatches():
 if dispatch['side']!='USA':continue
 for fixture in fixtures:
  outputs={}
  for label,model in [('before',before),('after',current)]:
   hand=(1,) if fixture=='only_payment' else (1,12)
   kw={'side':'USA','own_hand':hand,'cards_left':len(hand),'opponent_cards_left':5 if fixture=='downgraded_expiry' else 2}
   if label=='after' and fixture!='no_public_threat':kw['critical_response_ids']=(1,)
   context=model.PublicContext(**kw)
   group='same-fort-Cincinnati'
   choices=[]
   for n in hand:
    args=dict(id='pay-'+str(n),purpose='FORT',card_number=n,use='OC',target='Cincinnati',legal=True,minimum_ops=1)
    if fixture=='urgent_defense' and n==1:args.update(urgency=2)
    if fixture=='downgraded_expiry':args.update(urgency=4)
    if label=='after':args['payment_group']='other-effect' if fixture=='different_effect' and n==12 else group
    choices.append(model.Candidate(**args))
   selected,details=model.choose(context,dispatch,choices,cards)
   outputs[label]={'card':selected.card_number,'held_response_after':1 in (set(hand)-{selected.card_number})}
  expected=12 if fixture in {'material_same_payment','downgraded_expiry'} else 1
  assert outputs['after']['card']==expected,(dispatch['id'],fixture,outputs)
  rows.append({'dispatch':dispatch['id'],'fixture':fixture,'expected_after_card':expected,**outputs})
result={'scope':'144 paired declared-legal same-effect/payment-contract fixtures; not independent board positions, complete games or strategic win-rate evidence',
 'before_source_sha256':hashlib.sha256((ROOT/'evidence/pass03/policy_before.py').read_bytes()).hexdigest(),
 'after_source_sha256':hashlib.sha256((ROOT/'src/policy.py').read_bytes()).hexdigest(),
 'cases':rows,'all_after_contracts_pass':True,
 'material_response_retained_before':sum(r['before']['held_response_after'] for r in rows if r['fixture']=='material_same_payment'),
 'material_response_retained_after':sum(r['after']['held_response_after'] for r in rows if r['fixture']=='material_same_payment')}
(ROOT/'evidence/pass03/reaction_comparison.json').write_text(json.dumps(result,indent=2)+'\n')
print({k:v for k,v in result.items() if k!='cases'})
