#!/usr/bin/env python3
"""Exploratory paper-shortlist counterexample; conditional, not campaign play."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from combat import Battle,forecast
p=ROOT/'evidence/pass03/formation_fixture.json';fixture=json.loads(p.read_text())
forms=fixture['formations'];largest=max(forms,key=lambda f:(f['sp'],f['final_a_drm'],-f['strategy']))
remaining=[f for f in forms if f['id']!=largest['id']]
cheap=min(remaining,key=lambda f:(f['strategy'],-f['sp']))
combat=max(remaining,key=lambda f:(f['final_a_drm'],f['sp'],-f['strategy']))
forecasts={f['id']:forecast(Battle(f['sp'],fixture['defender']['sp'],f['final_a_drm'],fixture['defender']['final_d_drm'],resource_or_capital=True,defender_general=True,attacker_force='army' if f['army'] else 'corps'),include_rolls=True) for f in forms}
rows=[]
for gate in [18,24,27]:
 old=[f['id'] for f in [largest,cheap]];new=[f['id'] for f in [largest,combat]]
 rows.append({'gate':gate,'old_shortlist':old,'new_shortlist':new,'old_qualifying':[f for f in old if forecasts[f]['capture_pairs']>=gate],'new_qualifying':[f for f in new if forecasts[f]['capture_pairs']>=gate]})
assert all(not r['old_qualifying'] and r['new_qualifying']==['middle'] for r in rows)
assert forecasts['largest']['capture_pairs']==6 and forecasts['cheapest']['capture_pairs']==6 and forecasts['middle']['capture_pairs']==36
out={'scope':'One exploratory constructed legal-position/paper-shortlist example; three conditionalbattle forecasts, no fulloperation probabilities or campaign strength estimate','fixture_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'combat_source_sha256':hashlib.sha256((ROOT/'src/combat.py').read_bytes()).hexdigest(),'paper_baseline_source_sha256':json.loads((ROOT/'evidence/pass03/formation_baseline_excerpt.json').read_text())['source_sha256'],'paper_current_source_sha256':hashlib.sha256((ROOT/'docs/FORCE_PROCEDURE.md').read_bytes()).hexdigest(),'study_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'comparisons':rows,'forecasts':forecasts,'checks':{'threshold_cases_passed':3,'source_formation_cap':2,'new_formation_cap':2,'new_target_count':0,'extra_game_resources':0},'limits':['Supplied module map/general faces are the concrete source profile; not independent proof of all 2024 component equivalence','No generation of every legal action/route','Conditionalon specified battle,no playedresponse and defenderholding','Candidate screening policy only; no gamewinrate/no optimalityclaim','All moves and source-supply profile were hand-grounded; no complete reachability history from1861 proved']}
(ROOT/'evidence/pass03/formation_results.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'conditional_capture_pairs':{k:v['capture_pairs'] for k,v in forecasts.items()},'comparisons':rows},indent=2))

# Distinct named countercase to test the proposed replacement's side effects.
rp=ROOT/'evidence/pass03/formation_regression_fixture.json'
if rp.exists():
 s=json.loads(rp.read_text());fs=s['formations'];big=max(fs,key=lambda f:f['sp']);rest=[f for f in fs if f['id']!=big['id']]
 inexpensive=min(rest,key=lambda f:(f['strategy'],-f['sp']));rated=max(rest,key=lambda f:(f['final_a_drm'],f['sp'],-f['strategy']))
 ff={f['id']:forecast(Battle(f['sp'],3,f['final_a_drm'],f.get('final_d_drm',0),resource_or_capital=True,defender_general=True,attacker_force='army' if f['army'] else 'corps'),include_rolls=True) for f in fs}
 rr=[]
 for gate in [18,24,27]:
  before=[big['id'],inexpensive['id']];replacement=[big['id'],rated['id']];qualified=[n for n in before if ff[n]['capture_pairs']>=gate]
  bounded=before if qualified else before+[rated['id']]
  rr.append({'gate':gate,'baseline_qualifying':qualified,'always_replace_qualifying':[n for n in replacement if ff[n]['capture_pairs']>=gate],'failure_only_qualifying':[n for n in bounded if ff[n]['capture_pairs']>=gate],'failure_only_examined':len(bounded)})
 assert ff['cheapest']['capture_pairs']==24 and ff['high_rating']['capture_pairs']==0
 assert all(r['failure_only_qualifying']==r['baseline_qualifying'] for r in rr)
 out2={'scope':'One exploratory named low-SP countercase, conditional battle only; no game strength conclusion','fixture_sha256':hashlib.sha256(rp.read_bytes()).hexdigest(),'study_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'combat_source_sha256':hashlib.sha256((ROOT/'src/combat.py').read_bytes()).hexdigest(),'forecasts':ff,'comparisons':rr}
 (ROOT/'evidence/pass03/formation_regression_results.json').write_text(json.dumps(out2,indent=2)+'\n')
 print(json.dumps({'regression_capture_pairs':{k:v['capture_pairs'] for k,v in ff.items()},'comparisons':rr},indent=2))
