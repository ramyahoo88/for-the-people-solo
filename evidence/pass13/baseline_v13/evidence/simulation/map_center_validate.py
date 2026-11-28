"""Reproduce author structural checks for the frozen central map transcription.

Checks exact catalog identity and important source-transcribed exceptions; not
an independent movement/pressure oracle or a complete-map certification.
"""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
p = ROOT / 'data/simulation/map_center.json'
r = json.loads(p.read_text())
raw = json.loads((ROOT / 'data/module_spaces.json').read_text())['spaces']
catalog = {x['name']: x for x in raw}
checks = []


def check(name, condition):
    assert condition, name
    checks.append({'name': name, 'passed': True})


def edge(a, b, mode):
    return [x for x in r['edges'] if {x['a'], x['b']} == {a, b} and mode in x['modes']]


check('All100ownednodes match exactmodule names andstates',
      len(r['nodes']) == 100 and all(x['name'] in catalog and x['state'] == catalog[x['name']]['state'] for x in r['nodes']))
check('Ownedstates coverexactlyallcentralmodule spaces',
      {x['name'] for x in r['nodes']} == {x['name'] for x in raw if x['state'] in r['owned_states']})
check('All179edge endpoints reference realmodule spaces',
      len(r['edges']) == 179 and all(x['a'] in catalog and x['b'] in catalog and x['a'] != x['b'] for x in r['edges']))
check('DistinctedgeIDs', len({x['id'] for x in r['edges']}) == len(r['edges']))
check('Everycrossingmask uses both actualendpointnames',
      all(set(x['blue_bar_at_endpoints']) == {x['a'], x['b']} and
          all(v in [True, False, None] for v in x['blue_bar_at_endpoints'].values()) for x in r['edges']))
check('ClarksvilleNashvilleconfirmedlandrail exists', len(edge('Clarksville, TN', 'Nashville', 'rail')) == 1)
check('Independentnegativecontrol ColumbusGeorgetownhasnolandedge', not edge('Columbus, GA', 'Georgetown', 'rail') and not edge('Columbus, GA', 'Georgetown', 'road'))
cp = edge('Cairo', 'Paducah', 'road')
check('BothCairoPaducahroadarcs preservedwith oppositecrossingmasks',
      len(cp) == 2 and {tuple(x['blue_bar_at_endpoints'][n] for n in ['Cairo', 'Paducah']) for x in cp} == {(True, False), (False, True)})
check('MeridianDemopolisroad ends9andrail begins10',
      edge('Meridian', 'Demopolis', 'road')[0]['available_through_turn'] == 9 and
      edge('Meridian', 'Demopolis', 'rail')[0]['available_from_turn'] == 10)
special = [x for x in r['edges'] if 'special_path' in x['modes']]
check('NortheastALpaths keep sideactivationandLOCretreatinterceptrestrictions',
      len(special) == 2 and all(x['restrictions']['sides'] == ['CSA'] and
          x['restrictions']['requires_general'] and x['restrictions']['activation'] == ['3OC', 'Campaign'] and
          not any(x['restrictions'][k] for k in ['LOC', 'interception', 'retreat']) for x in special))
check('Guardedcoastalport associations areseparatefromlandedges',
      all(edge(f, q, 'coastal') and not edge(f, q, 'rail') and not edge(f, q, 'road')
          for f, q in [('Fort Morgan', 'Mobile'), ('Fort Pulaski', 'Savannah'), ('Fort Gadson', 'Columbus, GA')]))
check('TightPittsburgWaynesbororoad crossingpreserved',
      edge('Pittsburg Landing', 'Waynesboro', 'road')[0]['blue_bar_at_endpoints'] == {'Pittsburg Landing': True, 'Waynesboro': False})
check('Riverrecords do notclaim resolveddirectionalbars',
      all(all(v is None for v in x['blue_bar_at_endpoints'].values()) for x in r['edges'] if 'river' in x['modes']))
check('Unknownpressureandcompleteness remain explicit', r['graph_complete'] is False and bool(r['unresolved']))
degree = Counter(n for x in r['edges'] for n in [x['a'], x['b']])
check('Noownedspaceisolatedinthistranscription', all(degree[x['name']] for x in r['nodes']))
receipt = {
    'scope': 'Author structural/provenance validation of source-grounded CENTRAL map transcription. Not an independent map audit or a legal movement/naval-control engine.',
    'checked_utc': datetime.now(timezone.utc).isoformat(),
    'source_file': 'data/simulation/map_center.json', 'sha256': sha256(p.read_bytes()).hexdigest(),
    'validator_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
    'node_count': len(r['nodes']), 'edge_record_count': len(r['edges']),
    'nodes_by_state': dict(Counter(x['state'] for x in r['nodes'])),
    'edge_records_by_mode': dict(Counter(m for x in r['edges'] for m in x['modes'])),
    'source_properties': {
        'resource_spaces': {x['name']: x['properties']['resource_value'] for x in r['nodes'] if x['properties']['resource_value']},
        'ports': [x['name'] for x in r['nodes'] if x['properties']['port']],
        'north_edge_rail_exits': [x['name'] for x in r['nodes'] if x['properties']['north_edge_rail_exit']],
        'unionist_spaces': [x['name'] for x in r['nodes'] if x['properties']['unionist_space']]},
    'checks': checks, 'passed': len(checks), 'failed': 0, 'complete_games': 0,
    'limits': r['unresolved'], 'visual_crop_location': 'tmp/simulation_map_*.png only; commercial images excluded from deliverable'}
(ROOT / 'evidence/simulation/map_center_validation.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps({k: receipt[k] for k in ['sha256', 'node_count', 'edge_record_count', 'passed', 'failed']}))
