#!/usr/bin/env python3
"""Pinned structural postfix checks for the independently viewed central map.

The original visual source audit is retained; this script does not repeat it.
It needs no commercial image and does not certify legal actions/naval pressure.
"""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
EXPECTED='2d2fb49b05b7042f839e2c1b149d4c51c821ae6d928264ac77e56d83b1815233'
path=ROOT/'data/simulation/map_center.json'
actual=hashlib.sha256(path.read_bytes()).hexdigest()
assert actual==EXPECTED,'Central visual review is version-pinned; do not relabel changed data.'
r=json.loads(path.read_text())
before=json.loads((ROOT/'evidence/simulation/map_center_review_baseline.json').read_text())
checks=[]
def check(name,ok):
 checks.append({'name':name,'passed':bool(ok)})
 assert ok,name
def links(a,b,mode):return [e for e in r['edges'] if {e['a'],e['b']}=={a,b} and mode in e['modes']]
def mask(a,b,mode,expected):
 xs=links(a,b,mode)
 return len(xs)==1 and xs[0]['blue_bar_at_endpoints']==expected
check('Exact reviewed current hash',actual==EXPECTED)
check('All100 owned nodes retained',len(r['nodes'])==100 and r['nodes']==before['nodes'])
check('179 postfixed records',len(r['edges'])==179)
expected=[e for e in before['edges'] if e['id']!='center-090']
check('Only rejected false edge was removed',r['edges']==expected and len(before['edges'])==180)
check('No false ColumbusGA-Georgetown land connection',not any(e for e in r['edges'] if {e['a'],e['b']}=={'Columbus, GA','Georgetown'} and set(e['modes'])&{'rail','road','special_path'}))
check('Real Georgetown-Smithville rail retained',len(links('Georgetown','Smithville','rail'))==1)
allnames={n['name'] for n in json.loads((ROOT/'data/module_spaces.json').read_text())['spaces']}
check('All edge endpoints use real module names',all(e['a'] in allnames and e['b'] in allnames for e in r['edges']))
cp=links('Cairo','Paducah','road')
check('Both distinct Cairo-Paducah road arcs retained',len(cp)==2 and {tuple(sorted(e['blue_bar_at_endpoints'].items())) for e in cp}=={(('Cairo',False),('Paducah',True)),(('Cairo',True),('Paducah',False))})
for a,b,mode,flag_a,flag_b in [
 ('McKenzie','Dover, TN','rail',False,True),
 ('Paducah','Dover, TN','road',False,True),
 ('Dover, TN','Clarksville, TN','rail',False,True),
 ('Clarksville, TN','Nashville','rail',False,True),
 ('Bowling Green','Nashville','rail',False,True),
 ('Salem/Vandalia','Terre Haute','rail',False,True),
 ('Salem/Vandalia','Vincennes','rail',False,True),
 ('Alton','St. Louis','rail',True,False),
 ('Pittsburg Landing','Waynesboro','road',True,False),
 ('Zanesville','Wheeling','rail',False,True),
 ('Jackson, OH','Parkersburg','rail',False,True),
]:check(f'Directional endpoint bars {a}-{b}',mask(a,b,mode,{a:flag_a,b:flag_b}))
special=[e for e in r['edges'] if e['modes']==['special_path']]
check('Exactly the two restricted northeast-Alabama paths',len(special)==2 and {frozenset((e['a'],e['b'])) for e in special}=={frozenset(('Jacksonville, AL','Decatur, AL')),frozenset(('Jacksonville, AL','Kingston, GA'))})
check('Actual special-path permissions preserved',all(e['restrictions']=={'sides':['CSA'],'requires_general':True,'activation':['3OC','Campaign'],'LOC':False,'interception':False,'retreat':False,'source_rule':'2024 5.10'} for e in special))
road=links('Meridian','Demopolis','road');rail=links('Meridian','Demopolis','rail')
check('Dated Meridian-Demopolis road-to-rail timing',len(road)==len(rail)==1 and road[0]['available_from_turn']==1 and road[0]['available_through_turn']==9 and rail[0]['available_from_turn']==10)
coastal=[e for e in r['edges'] if e['modes']==['coastal']]
check('Three coastal associations stay separate from land edges',len(coastal)==3 and {frozenset((e['a'],e['b'])) for e in coastal}=={frozenset(('Fort Morgan','Mobile')),frozenset(('Fort Pulaski','Savannah')),frozenset(('Fort Gadson','Columbus, GA'))})
check('Incomplete graph remains explicitly declared',r['graph_complete'] is False and bool(r['unresolved']))
receipt={'scope':'Independent visual incident-edge audit of all100 owned central nodes/180pre-fixrecords with one false rail removed; pinned structural postfix checks, not a complete legal-action or river-pressure audit.','reviewed_map_sha256':'be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99','baseline_json_sha256':'3ab487bd46ef167c3886993a0c9294827cbc466a97a053baaf1daf9190ba309d','json_sha256':actual,'nodes':100,'prior_records':180,'current_records':179,'confirmed_findings':[{'id':'MC-01','kind':'false rail edge','edge':'Columbus, GA-Georgetown','prior_id':'center-090','status':'removed','source_crop':[3480,3010,3930,3450],'impact':'Would grant a nonexistent ordinary/strategic rail shortcut and LOC connection.'}],'visually_reviewed_owned_nodes':100,'land_special_coastal_records_reviewed_before_fix':161,'river_records_not_certified_as_complete_topology':19,'checks':checks,'passed':all(x['passed'] for x in checks),'check_count':len(checks),'limits':['Source is supplied2014 map; full2024 physical equivalence not certified','Finite human visual review can still miss an error','No complete naval-control pressure/ocean topology audit','Structural edge tests are not legal-action generation','No game/campaign/physical playtest/strength result'],'full_games':0}
(ROOT/'evidence/simulation/map_center_review_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({'passed':receipt['passed'],'checks':len(checks),'json_sha256':actual,'nodes':100,'records':179,'full_games':0}))
