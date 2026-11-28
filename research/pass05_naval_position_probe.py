"""Execute only the supplied decision fixture; external map/LOC legality remains manual."""
from pathlib import Path
import json,sys,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.naval_choice import NavalPlan,prefer_gun_safety
p=ROOT/'evidence/pass05/naval_position.json';d=json.loads(p.read_text());plans=[NavalPlan(**x) for x in d['plans']]
assert all(x.carried_sp==1 and x.exposed_sp==1 and x.card_number==12 for x in plans)
assert [x.gun_successes for x in plans]==[3,6]
results={x.id:prefer_gun_safety(plans,x.id) for x in plans}
assert results=={'Cairo':'Nashville','Nashville':'Nashville'}
r={'scope':'Two baseline-order executions of externally source-checked named naval fixture; not automated route/LOC legality or game','selected':results,'fixture_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256((ROOT/'src/naval_choice.py').read_bytes()).hexdigest()}
(ROOT/'evidence/pass05/naval_position_execution.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
