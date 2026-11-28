"""Pinned checks for the independently source-reviewed eastern transcription.

This repeats data/postfix bindings only. It is not a new visual source audit,
not a naval-control engine, and not a complete-game simulation.
"""
from pathlib import Path
import json,hashlib,collections
ROOT=Path(__file__).resolve().parents[2]
PATH=ROOT/'data/simulation/map_east.json'
EXPECTED='f6f453044ee4eb4d4d7b0ce06445ced2ed85b2d13d6c01ac9e0b6cd8d9cdd4a0'
actual=hashlib.sha256(PATH.read_bytes()).hexdigest()
assert actual==EXPECTED,'Eastern visual review is version-pinned: changed data needs new review before receipt write.'
r=json.loads(PATH.read_text());oldp=ROOT/'evidence/simulation/map_east_before_review.json';old=json.loads(oldp.read_text())
assert hashlib.sha256(oldp.read_bytes()).hexdigest()=='144d99f9593bed56bba5ca63e3cdb346339e6da001a4914c86c8fdcbb8045acc'
checks={}
def check(n,v):assert v,n;checks[n]=bool(v)
def key(e):return (tuple(sorted((e['a'],e['b']))),tuple(e['modes']))
def edge(a,b,mode):
 found=[e for e in r['edges'] if {e['a'],e['b']}=={a,b} and e['modes']==[mode]]
 assert len(found)==1,(a,b,mode)
 return found[0]
nodes={n['name']:n for n in r['nodes']};oldmap={key(e):e for e in old['edges']};newmap={key(e):e for e in r['edges']}
check('exact_final_reviewed_hash',actual==EXPECTED)
check('all84_nodes_preserved_exactly',len(nodes)==84 and r['nodes']==old['nodes'])
check('all144_preexisting_records_preserved_exactly',len(oldmap)==144 and all(newmap.get(k)==v for k,v in oldmap.items()))
added={key(e) for e in r['edges']}-set(oldmap)
check('only_two_source_confirmed_roads_added',len(r['edges'])==146 and added=={(('Pittsburgh','Uniontown'),('road',)),(('Fayetteville, NC','Goldsboro'),('road',))})
for a,b in [('Pittsburgh','Uniontown'),('Goldsboro','Fayetteville, NC')]:
 e=edge(a,b,'road');check(a+'--'+b+':real_ordinary_road',e['available_from_turn']==1 and e['ordinary_strategy_movement'] is True and e['blue_bar_at_endpoints']=={a:False,b:False})
check('wilderness_five_real_roads_retained',{e['b'] if e['a']=='Wilderness' else e['a'] for e in r['edges'] if 'Wilderness' in (e['a'],e['b']) and e['modes']==['road']}=={'Culpepper','Manassas','Gordonsville','Fredericksburg','Hanover'})
check('richmond_drewys_road_tightly_reconfirmed',edge('Richmond','Drewys Bluff','road')['ordinary_strategy_movement'] is True)
bo=edge('Grafton','Harpers Ferry','rail')['restrictions']
check('BO_preserves_actual_restricted_permissions',bo=={'side':'USA','ordinary_strategy_movement':False,'strategic_movement':True,'loc':True,'ordinary_interception':False,'ordinary_retreat':False,'event_exception':'Chattanooga Operational Concentration under4.51/10.24'})
check('danville_greensboro_road_and_dated_rail',edge('Danville','Greensboro','road')['available_from_turn']==1 and edge('Danville','Greensboro','rail')['available_from_turn']==10)
expectedbars={('Manassas','Washington, DC'):{'Manassas':False,'Washington, DC':True},('Zanesville','Wheeling'):{'Zanesville':False,'Wheeling':True},('Jackson, OH','Parkersburg'):{'Jackson, OH':False,'Parkersburg':True}}
for (a,b),bars in expectedbars.items():assert edge(a,b,'rail')['blue_bar_at_endpoints']==bars
positives=[e for e in r['edges'] if any(v is True for v in e['blue_bar_at_endpoints'].values())]
check('all_three_endpoint_bar_records_match_source',len(positives)==3)
ports={'Acquia Creek','Annapolis','Atlantic City','Baltimore','Charleston, SC','Charleston, WV','Dover, DE','Fort Fisher','Fort Monroe','Fort Sumter','Morehead City','New Bern','Norfolk','Parkersburg','Philadelphia','Urbanna','Washington, DC','Wheeling','Wilmington, DE','Wilmington, NC'}
check('actual20_ports_match_visible_symbols',{n for n,x in nodes.items() if x['properties']['port']}==ports)
check('actual_three_resource_values_match_source',{n:x['properties']['resource_value'] for n,x in nodes.items() if x['properties']['resource_value']}=={'Fayetteville, NC':3,'Charleston, SC':3,'Richmond':12})
check('actual_five_union_state_capitals_match_source',{n for n,x in nodes.items() if x['properties']['union_state_capital']}=={'Dover, DE','Annapolis','Trenton','Harrisburg','Philadelphia'})
check('four_north_exit_rails_match_source',{n for n,x in nodes.items() if x['properties']['north_exit_rail']}=={'Pittsburgh','Harrisburg','Philadelphia','Trenton'})
check('four_printed_state_control_tables_match_source',r['state_control_parameters']=={'Virginia':{'threshold':14,'printed_spaces':29,'sw':15},'West Virginia':{'threshold':4,'printed_spaces':7,'sw':5},'North Carolina':{'threshold':10,'printed_spaces':17,'sw':7},'South Carolina':{'threshold':9,'printed_spaces':12,'sw':7}})
coastals={frozenset((e['a'],e['b'])) for e in r['edges'] if e['modes']==['coastal']}
check('three_coastal_relations_not_land_edges',coastals=={frozenset(('Fort Monroe','Norfolk')),frozenset(('Fort Fisher','Wilmington, NC')),frozenset(('Fort Sumter','Charleston, SC'))} and all(not any(m in {'rail','road'} for m in e['modes']) for e in r['edges'] if frozenset((e['a'],e['b'])) in coastals))
check('full_fidelity_blockers_remain',{'2024-physical-parity','naval-pressure-network','special-rule-enforcement'}<={x['id'] for x in r['unresolved']})
receipt={'scope':'Independent visual2014-map transcription audit of all84easternnodes/144existingrecords plus two source-confirmed additions,146finalrecords; version-pinned postfix checks only on rerun','reviewed_source_map_sha256':'be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99','baseline_sha256':'144d99f9593bed56bba5ca63e3cdb346339e6da001a4914c86c8fdcbb8045acc','reviewed_final_sha256':actual,'reviewed_nodes':84,'reviewed_existing_edge_records':144,'confirmed_missing_roads_corrected':2,'final_edge_records':146,'reviewed_modes':dict(collections.Counter(m for e in r['edges'] for m in e['modes'])),'checks':checks,'passed':sum(checks.values()),'failed':0,'commercial_source_reopened_by_check_script':False,'full_games':0,'physical_trials':0,'full_legal_map_certified':False,'remaining_limits':['Full2024physicalartparity unverified','Navalpressure/oceanconnections/actualcrossingpermissions not implemented by this audit','Independentvisual audit is finitehuman source inspection, not a formalproof of every connectionabsence','No fullgame or strength claim']}
(ROOT/'evidence/simulation/map_east_review_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
