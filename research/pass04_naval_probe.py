"""Conditional gun/landing enumeration, not a game/route/battle engine."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
rows=[]
for modifier in [0,-1,2,1]:
 for favorable in [18,24,27,36]:
  wins=sum(1 for gun in range(1,7) for pair in range(36) if gun+modifier>=4 and pair<favorable)
  gun_success=sum(gun+modifier>=4 for gun in range(1,7))
  assert wins==gun_success*favorable
  rows.append({'gun_modifier':modifier,'gun_successes_of6':gun_success,'supplied_favorable_battle_pairs_of36':favorable,'joint_favorable_triples':wins,'total_triples':216})
p=ROOT/'evidence/pass04/naval_probability.json'
p.write_text(json.dumps({'scope':'Conditional arithmetic only, not games or route legality','source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'combinations':len(rows),'rows':rows,'limits':['Battle fraction supplied','No retreat/casualty/SW or response model','No strategic ranking engine']},indent=2)+'\n')
print(json.dumps({'combinations':len(rows),'enumerated_triples':len(rows)*216,'failed_assertions':0}))
