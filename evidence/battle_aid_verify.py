#!/usr/bin/env python3
"""Independent table/prospect/build checks for the paper aid, not campaigns."""
from pathlib import Path
import os
import hashlib,importlib.util,json,re,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts'))
from combat import Battle,forecast
from build_battle_aid import minima,defense_maxima,digest
spec=importlib.util.spec_from_file_location('independent',ROOT/'research/design_combat_probe.py');probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)
raw=json.loads((ROOT/'evidence/combat_tables.json').read_text())['tables'];ms=minima(raw)
examples={'small':(3,2),'medium':(6,6),'large':(10,10)}
raw_checks=0
for key,table in raw.items():
 size=key.split('_')[0];a,d=examples[size];protected=key.endswith('resource_capital')
 for adrm in range(10):
  for ddrm in range(10):
   expected=probe.probe(a,d,adrm,ddrm,resource_or_capital=protected)['raw_attacker_wins']
   assert table[adrm][ddrm]==expected,(key,adrm,ddrm);raw_checks+=1
 for ddrm,row in enumerate(ms[key]):
  for minimum,threshold in zip(row,[27,24,18]):
   if minimum is None:assert max(table[a][ddrm] for a in range(10))<threshold
   else:
    assert table[minimum][ddrm]>=threshold
    assert all(table[a][ddrm]<threshold for a in range(minimum))
# Proof-by-enumeration over all small/medium/large positive force pairs1..15
# satisfying the aid's sufficient (not necessary) survival floors.
fast=0
for a in range(1,16):
 for d in range(1,16):
  total=a+d;size='small' if total<=5 else 'medium' if total<=19 else 'large'
  floors={'small':(3,2),'medium':(4,4),'large':(7,6)}[size]
  if a<floors[0] or d<floors[1]:continue
  for adrm in range(10):
   for ddrm in range(10):
    for protected in [False,True]:
     for fort in [False,True]:
      f=forecast(Battle(a,d,adrm,ddrm,resource_or_capital=protected,defender_fort=fort),include_rolls=False)
      assert f['attacker_alive_pairs']==36 and f['defender_alive_pairs']==36
      assert f['battle_win_pairs']==f['capture_pairs'];fast+=1
low=0
for a in range(3,13):
 for d in range(4):
  for protected in [False,True]:
   for general in [False,True]:
    f=forecast(Battle(2,1,a,d,resource_or_capital=protected,defender_general=general),include_rolls=False)
    assert f['capture_pairs']==36 and f['attacker_alive_pairs']==36;low+=1
# Rebuild in separate output directories and compare the actual shipped PDF.
with tempfile.TemporaryDirectory() as td:
 paths=[]
 for n in ['a','b']:
  path=Path(td)/n/'aid.pdf';path.parent.mkdir()
  subprocess.run([sys.executable,str(ROOT/'scripts/build_battle_aid.py'),'--output',str(path)],check=True,capture_output=True)
  paths.append(path)
 original=ROOT/'output/For_the_People_Battle_Aid.pdf'
 assert paths[0].read_bytes()==paths[1].read_bytes()==original.read_bytes()
import fitz
pdf=fitz.open(original);assert len(pdf)==4
text='\n'.join(p.get_text() for p in pdf)
assert '27/36' in text and '24/36' in text and '18/36' in text
assert 'no fixed 12/36 minimum' in ' '.join(text.split())
chunks=pdf[0].get_text().split('Def DRM\n27/36\n24/36\n18/36\n')[1:]
assert len(chunks)==6
printed_checks=0
for chunk,key in zip(chunks,[size+'_'+suffix for size in ['small','medium','large'] for suffix in ['other_space','resource_capital']]):
 lines=chunk.splitlines()[:40]
 expected=[]
 for d,row in enumerate(ms[key]):expected.extend([str(d) if d<9 else '9+',*[str(v) if v is not None else '-' for v in row]])
 assert lines==expected,(key,lines,expected)
 printed_checks+=30
defense=defense_maxima(raw)
assert defense==json.loads((ROOT/'tests/fixtures/defense_tables_audit.json').read_text())['tables']
chunks=pdf[3].get_text().split('Bot DRM\nC <=9\nS <=12\nP <=18\n')[1:]
assert len(chunks)==6,repr(pdf[3].get_text())
printed_defense=0
for chunk,key in zip(chunks,[size+'_'+suffix for size in ['small','medium','large'] for suffix in ['other_space','resource_capital']]):
 lines=chunk.splitlines()[:40];expected=[]
 for d,row in enumerate(defense[key]):expected.extend(['9+' if d==9 else str(d),*['9+' if v==9 else str(v) if v is not None else '-' for v in row]])
 assert lines==expected,(key,lines,expected)
 printed_defense+=30
for page in pdf:
 for b in page.get_text('blocks'):assert 0<=b[0]<b[2]<=page.rect.width+.1 and 0<=b[1]<b[3]<=page.rect.height+.1
receipt={'scope':'Conditional battle/table/build verification only; no campaign or tabletop playtest',
 'source_hashes':{str(p.relative_to(ROOT)):digest(p) for p in [ROOT/'src/combat.py',ROOT/'evidence/combat_tables.json',ROOT/'research/design_combat_probe.py',ROOT/'scripts/build_battle_aid.py',ROOT/'docs/BATTLE_AID.md',ROOT/'evidence/battle_aid_verify.py']},
 'independent_raw_table_entries':raw_checks,'minimum_drm_entries':180,'printed_pdf_cells_match_source':printed_checks,'printed_defense_cells_match_audit':printed_defense,'fast_path_conditional_forecasts':fast,'low_sp_shortcut_conditional_forecasts':low,
 'total_sweep_die_pairs':(fast+low)*36,'two_fresh_builds_and_shipped_byte_identical':True,'pdf_sha256':digest(original),'pdf_pages':len(pdf),'pdf_text_within_page_bounds':True,
 'limits':['Survivor floors sufficient not necessary','Counts before retreat,leader casualties,fulloperationresponses','Landfortsurvival inference remains recorded','No empirical paper usability trial']}
out=Path(os.environ.get('FTP_VERIFY_OUTPUT',ROOT/'tmp/battle-aid-checks'));out.mkdir(parents=True,exist_ok=True)
(out/'battle_aid_verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
(out/'battle_aid_minimum_tables.json').write_text(json.dumps({'thresholds':[27,24,18],'tables':ms},indent=2)+'\n')
print(json.dumps(receipt,indent=2))
