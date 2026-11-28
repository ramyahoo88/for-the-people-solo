"""Structure checks for one visually transcribed region; not a legal-map oracle."""
from pathlib import Path
import hashlib,json,collections
ROOT=Path(__file__).resolve().parents[2]
p=ROOT/'data/simulation/map_west.json';r=json.loads(p.read_text())
source=json.loads((ROOT/'data/module_spaces.json').read_text())['spaces'];names={x['name'] for x in source}
owned={x['name'] for x in source if x['state'] in set(r['owned_states'])}
checks={}
def check(k,v):assert v,k;checks[k]=bool(v)
check('all60exactownednodes',len(owned)==60 and {x['name'] for x in r['nodes']}==owned)
check('all107edge_records',len(r['edges'])==107)
seen=set();degree=collections.Counter()
for e in r['edges']:
 assert e['a'] in names and e['b'] in names
 assert e['a']!=e['b'];assert e['a'] in owned or e['b'] in owned
 key=(tuple(sorted((e['a'],e['b']))),tuple(e['modes']));assert key not in seen;seen.add(key)
 assert set(e['blue_bar_at_endpoints'])=={e['a'],e['b']}
 for mode in e['modes']:assert mode in e['mode_available_from_turn']
 degree.update([e['a'],e['b']])
check('edge_endpoints_no_self_or_duplicate',True)
check('all_ownednodes_have_incident_record',all(degree[n]>0 for n in owned))
check('required_node_properties_resolved',all(x['properties'][k] is not None for x in r['nodes'] for k in ['resource_value','port','coastal_fort','union_state_capital']))
meridian=next(e for e in r['edges'] if {e['a'],e['b']}=={'Meridian','Demopolis'})
check('dated_rail_preserves_initial_road',meridian['modes']==['road','rail'] and meridian['mode_available_from_turn']=={'road':1,'rail':10})
ca=next(e for e in r['edges'] if {e['a'],e['b']}=={'Ironton','Cairo'})
check('cairo_bar_is_endpoint_specific',ca['blue_bar_at_endpoints']=={'Ironton':False,'Cairo':True})
check('naval_pressure_not_certified',all(e.get('pressure_topology_verified') is False for e in r['edges'] if e['modes']==['river']))
check('completelegalmap_not_claimed',r['complete_legal_map'] is False and len(r['unresolved'])==5)
check('west_ownership_excludes_DC',not any(x['state']=='DC' for x in r['nodes']))
receipt={'scope':'Western map structural transcription checks only, not independent visual verification or full legality','checks':checks,'passed':sum(checks.values()),'failed':0,'counts':r['counts'],'map_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_module_spaces_sha256':hashlib.sha256((ROOT/'data/module_spaces.json').read_bytes()).hexdigest(),'full_games':0,'commercial_source_rechecked':False}
(ROOT/'evidence/simulation/map_west_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
