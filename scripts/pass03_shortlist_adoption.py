"""Adopted failure-only shortlist versus fixed baseline on two declared fixtures."""
from pathlib import Path
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from formation_search import Formation,shortlist
from combat import Battle,forecast
rows=[]
for filename in ['formation_fixture.json','formation_regression_fixture.json']:
 p=ROOT/'evidence/pass03'/filename;s=json.loads(p.read_text());forms=[]
 for f in s['formations']:
  d=f.get('final_d_drm',s['defender'].get('final_d_drm',0))
  out=forecast(Battle(f['sp'],3,f['final_a_drm'],d,resource_or_capital=True,defender_general=True,attacker_force='army' if f['army'] else 'corps'))
  forms.append(Formation(f['name'],f['sp'],f['strategy'],f['final_a_drm'],out['capture_pairs']))
 for gate in [18,24,27]:
  old=shortlist(forms,gate,fallback=False);new=shortlist(forms,gate)
  assert set(old['qualified'])<=set(new['qualified'])
  if old['qualified']:assert old==new
  assert len(new['examined'])<=3
  rows.append({'fixture':s['id'],'threshold':gate,'before':old,'adopted':new})
r={'scope':'Six matched conditional shortlist cases from two constructed named positions; no campaign or win-rate estimate','source_hash':hashlib.sha256((ROOT/'src/formation_search.py').read_bytes()).hexdigest(),'comparisons':rows,'initial_acceptable_plans_preserved':True,'additional_inspection_only_after_initial_failure':True}
(ROOT/'evidence/pass03/shortlist_adoption.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
