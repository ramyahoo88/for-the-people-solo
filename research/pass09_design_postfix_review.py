from pathlib import Path
import json, hashlib, datetime
import fitz
r=Path(__file__).resolve().parents[1]; e=r/'evidence/pass09/design'; baseline=e/'source_and_witness.json'
baseline_bytes=baseline.read_bytes(); b=json.loads(baseline_bytes)
j=json.loads((r/'data/event_policy.json').read_text()); row=next(c for c in j['cards'] if c['number']==4)
h=(r/'output/For_the_People_Dispatch_Helper.html').read_text(); d,_=json.JSONDecoder().raw_decode(h.split('const DATA=',1)[1])
with fitz.open(r/'output/For_the_People_Event_Guide.pdf') as pdf:
    fresh_pdf_text='\n'.join(page.get_text(sort=False) for page in pdf)
flat=' '.join(fresh_pdf_text.split())
phrases=['highest vulnerable subordinate offense+defense','cavalry subordinate present','more vulnerable subordinates','proximity to the active objective','global Dispatch ties']
checks={
'helper_all130_events_exact_source': d['events']==j['cards'] and len(d['events'])==130,
'helper_all_selectors_exact_source':d['selectors']==j['selector_definitions'],
'selector17_unchanged_from_frozen_baseline':j['selector_definitions']['ENEMY_ARMY_ROSTER']==b['selector'],
'row4_canonical_order':all(x in row['guidance'] for x in phrases) and [row['guidance'].index(x) for x in phrases]==sorted(row['guidance'].index(x) for x in phrases),
'row4_minimum2_and_random_victim':'at least two subordinate generals, counting cavalry generals' in row['guidance'] and 'Randomly determine the actual victim as instructed.' in row['guidance'],
'pdf_row4_final_text':all(x in flat for x in phrases+['at least two subordinate generals, counting cavalry generals','Randomly determine the actual victim as instructed.']),
'pdf_routine17_final_text':'(offense+defense), then cavalry subordinate present, then' in flat and 'more vulnerable subordinates, then nearest current plan.' in flat,
'all130_fallbacks_include_other_useful_eligible_events_before_discard':all('including other useful eligible held events before a permitted discard' in c['fallback'] for c in j['cards']),
'pdf_intro_eligible_event_fallback':'check useful OC plays and other eligible held events before a permitted discard.' in flat,
'helper_ui_eligible_event_fallback':'include eligible events among the useful fallbacks before discarding' in h,
'main_eligible_event_fallback':'or play a useful eligible event.' in (r/'docs/DESIGN_SPECIFICATION.md').read_text(),
'quick_eligible_event_fallback':'including an eligible event, before legally discarding' in (r/'docs/QUICK_REFERENCE.md').read_text(),
}
armies=b['position']['armies']; key=lambda a:(-a['highest_score'],-int(a['cavalry_present']),-a['vulnerable_count'],a['space'])
winner=min(armies,key=key)['space'];checks['original_named_witness_row_and_routine_both_columbus']=winner=='Columbus, OH'
control=[dict(a) for a in armies];control[0]['highest_score']=6;checks['actual_Sherman_rating_first_control_still_Cincinnati']=min(control,key=key)['space']=='Cincinnati, OH'
assert all(checks.values()),checks
paths=['data/event_policy.json','data/dispatch_decks.json','docs/DESIGN_SPECIFICATION.md','docs/QUICK_REFERENCE.md','src/helper.template.html','output/For_the_People_Event_Guide.pdf','output/For_the_People_Dispatch_Helper.html','output/For_the_People_Bot_Rules.pdf','output/For_the_People_Quick_Reference.pdf','output/For_the_People_Print_and_Play.pdf']
out=dict(reviewed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),method='Final source, delivered PDF text and helper embedded-data/display-contract review; static named-position interpretation, not browser, event-engine or campaign execution',baseline_receipt_sha256=hashlib.sha256(baseline_bytes).hexdigest(),final_hashes={s:hashlib.sha256((r/s).read_bytes()).hexdigest() for s in paths},row4=row,selector=j['selector_definitions']['ENEMY_ARMY_ROSTER'],checks=checks,check_count=len(checks),named_witness_choice=winner,rating_first_control='Cincinnati, OH',verification_note='Initial exact-phrase checks on layout-mode PDF text had2false negatives from interleaved columns. Raw-mode extraction preserved paragraph order and passed. The final reproducible check freshly opens the actual delivered PDF with fitz and get_text(sort=False), ignoring cached text; all14checks pass. No manuscript correction was needed.')
(e/'postfix_review.json').write_text(json.dumps(out,indent=2)+'\n');assert baseline.read_bytes()==baseline_bytes
print(json.dumps(dict(check_count=len(checks),all_passed=all(checks.values()),baseline_preserved=True,event_source_sha256=out['final_hashes']['data/event_policy.json']),indent=2))
