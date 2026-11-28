"""Independent source-number probes for the conditional combat model.

Run from project root: python3 research/rules_combat_probe.py
These six checks are not full games or a battle-rule certification.
"""
from pathlib import Path
import sys
import hashlib
import json
import os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.combat import Battle, resolve_roll, forecast

out={}
r=resolve_roll(Battle(3,6,2,3,attacker_force='corps',defender_general=True),6,4)
assert (r['battle_winner'],r['attacker_sp_before_retreat'],r['defender_sp_before_retreat'])==('attacker',1,4)
out['2024_p34_example1']=r
r=resolve_roll(Battle(2,1,3,2,resource_or_capital=True,defender_fort=True,attacker_force='corps'),4,3)
assert (r['battle_winner'],r['occupation'],r['attacker_sp_before_retreat'],r['defender_sp_before_retreat'])==('defender','defender',1,0)
out['2024_p34_example2_exact_modifiers']=r
r=resolve_roll(Battle(12,14,4,8,defender_general=True),4,2)
assert (r['battle_winner'],r['occupation'],r['attacker_sp_before_retreat'],r['defender_sp_before_retreat'])==('defender','defender',6,10)
out['2024_p33_gettysburg']=r
f=forecast(Battle(1,0,4,2,defender_fort=True,naval=True,attacker_force='division'),include_rolls=False)
assert f['capture_pairs']==0
out['legal_ungarrisoned_assault1SP']=f
f=forecast(Battle(2,0,4,2,defender_fort=True,naval=True,attacker_force='division'),include_rolls=False)
assert f['capture_pairs']==36
out['legal_ungarrisoned_assault2SP']=f
f=forecast(Battle(2,1,3,2,defender_fort=True,attacker_force='corps'),include_rolls=False)
assert f['capture_pairs']==18
out['legal_land_fort18of36_capture']=f
root=Path(__file__).resolve().parents[1]
out['reviewed_source_sha256']=hashlib.sha256((root/'src/combat.py').read_bytes()).hexdigest()
destination=Path(os.environ.get('FTP_VERIFY_OUTPUT',root/'tmp/component-checks'));destination.mkdir(parents=True,exist_ok=True)
(destination/'rules_combat_independent_results.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
print(json.dumps({'checks':6,'passed':True,'source_sha256':out['reviewed_source_sha256']},sort_keys=True))
