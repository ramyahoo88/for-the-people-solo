"""Recheck pass13 event source bindings; --strict reopens the commercial ZIP.

The eight-symbol visual inspection is retained evidence. The strict pixel probe
checks every original-CSA ordinary node at the declared bottom-symbol point;
this reproduces the color inventory, not the human reading of every card.
"""
from pathlib import Path
import argparse
import hashlib
import io
import json
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.board_events import BOARD_EVENT_IDS,PRO_UNION_SPACES,PRO_UNION_SOURCE_MAP_SHA256

def check(strict=False):
    expected={'Clinton','Cleveland, TN','Knoxville','Rodgersville','Morgantown','Greenville, SC','Spartanburg','Alston'}
    checks=[{'name':'eight_symbol_inventory_binding','passed':set(PRO_UNION_SPACES)==expected},
            {'name':'branch_registry_identity_count','passed':len(BOARD_EVENT_IDS)==55}]
    if strict:
        from PIL import Image
        source=ROOT.parent/'upload/For_the_People_3.5.vmod.zip'
        with zipfile.ZipFile(source) as z:
            data=z.read('images/FTP map-2014C BR.png')
            checks.append({'name':'original_map_sha256','passed':hashlib.sha256(data).hexdigest()==PRO_UNION_SOURCE_MAP_SHA256})
            image=Image.open(io.BytesIO(data)).convert('RGB')
            inventory=json.loads((ROOT/'data/module_spaces.json').read_text())['spaces']
            found={}
            sampled=0
            for row in inventory:
                if row['initial_home_side']=='CSA' and row['kind']!='coastal_fort':
                    sampled+=1
                    rgb=image.getpixel((row['x'],row['y']+35))
                    if all(abs(a-b)<12 for a,b in zip(rgb,(117,190,233))):
                        found[row['name']]={'point':[row['x'],row['y']+35],'rgb':list(rgb)}
            checks.append({'name':'all_original_csa_node_bottom_symbol_pixels','passed':set(found)==expected,'nodes_sampled':sampled,'found':found})
            cards=json.loads((ROOT/'data/module_cards.json').read_text())
            mismatches=[]
            for card in cards:
                if card['number'] in BOARD_EVENT_IDS:
                    if hashlib.sha256(z.read(card['image_member'])).hexdigest()!=card['image_sha256']:mismatches.append(card['number'])
            checks.append({'name':'55_card_source_image_hashes','passed':not mismatches,'mismatches':mismatches})
    return {'scope':'Source bindings and retained visual-symbol inventory; not games or new rules accuracy percentage',
            'strict_original_reopened':strict,'passed':all(x['passed'] for x in checks),'checks':checks}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--strict',action='store_true')
    args=parser.parse_args();result=check(args.strict)
    print(json.dumps(result,sort_keys=True,indent=2))
    raise SystemExit(0 if result['passed'] else 1)
