"""Version-pinned reproduction of a bounded independent WEST source review.

The original map was visually read independently. This script binds source
contracts to the reviewed data; it does not repeat a new visual source audit,
certify naval-pressure topology or establish complete-game legality.
"""
from hashlib import sha256
from pathlib import Path
from collections import Counter
import json

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'data/simulation/map_west.json'
EXPECTED = '8b5db80b4b10bdc07436bc6a899b5c1344d045d947c3ec8ae88c465a6bede392'
actual = sha256(P.read_bytes()).hexdigest()
assert actual == EXPECTED, 'Historical West visual review is version-specific; changed graph requires a separate review.'
r = json.loads(P.read_text())
checks = []


def check(name, condition):
    assert condition, name
    checks.append({'name': name, 'passed': True})


def find(a, b, mode):
    return [x for x in r['edges'] if {x['a'], x['b']} == {a, b} and mode in x['modes']]


def bar(a, b, at):
    records = [x for x in r['edges'] if {x['a'], x['b']} == {a, b} and any(m in x['modes'] for m in ['road', 'rail'])]
    assert len(records) == 1
    return records[0]['blue_bar_at_endpoints'][at]


land = [x for x in r['edges'] if any(m in x['modes'] for m in ['road', 'rail'])]
owned = {x['name'] for x in r['nodes']}
check('Frozenhashbeforeanyreceiptwrite', actual == EXPECTED)
check('Exactly60ownednodesand107records', (len(r['nodes']), len(r['edges'])) == (60, 107))
check('Exactly84incidentlandrecords', len(land) == 84 and all(x['a'] in owned or x['b'] in owned for x in land))
check('MissouriwesterntriangleandSpringfieldroads', all(find(a, b, 'road') for a, b in [
    ('St. Joseph', 'Lexington, MO'), ('St. Joseph', 'Kansas City'), ('Kansas City', 'Lexington, MO'),
    ('Kansas City', 'Springfield, MO'), ('Springfield, MO', 'Rolla'), ('Springfield, MO', 'Fayetteville, AR')]))
check('AltonStLouisbaronlyAlton', bar('Alton', 'St. Louis', 'Alton') is True and bar('Alton', 'St. Louis', 'St. Louis') is False)
check('CairoIrontonroadcrossesCairobar', bar('Ironton', 'Cairo', 'Cairo') is True and bar('Ironton', 'Cairo', 'Ironton') is False)
check('StLouiseastandMemphiswestbars', bar('St. Louis', 'Salem/Vandalia', 'St. Louis') is True and bar('Madison', 'Memphis', 'Memphis') is True)
check('LittleRocktopandrightrailroadentrymasks', bar('Little Rock', 'Clarksville, AR', 'Little Rock') is True and
      bar('Little Rock', 'Elizabeth', 'Little Rock') is True and bar('Little Rock', 'Camden, AR', 'Little Rock') is False)
check('ArkansasPostElizabethlandentryhasnobar', bar('Elizabeth', 'Arkansas Post', 'Arkansas Post') is False)
check('Vicksburgwestcrossingdiffersfromeastlandentry', bar('Monroe', 'Vicksburg', 'Vicksburg') is True and bar('Jackson, MS', 'Vicksburg', 'Vicksburg') is False)
m = find('Meridian', 'Demopolis', 'rail')[0]
check('Actual5point93constructionroad1rail10', m['mode_available_from_turn'] == {'road': 1, 'rail': 10})
check('NoimaginedRedRiverlandedges', not find('Grand Ecore', 'Alexandria', 'road') and not find('Grand Ecore', 'Alexandria', 'rail') and
      not find('Shreveport', 'Grand Ecore', 'road') and not find('Shreveport', 'Grand Ecore', 'rail'))
check('Texasroadchainisnotrail', bool(find('Marshall', 'Nacodoches', 'road')) and bool(find('Nacodoches', 'Sabine City', 'road')) and
      not find('Marshall', 'Nacodoches', 'rail') and not find('Nacodoches', 'Sabine City', 'rail'))
check('FloridaStAugustineroadsandCedarKeyrail', bool(find('Baldwin', 'St. Augustine', 'road')) and bool(find('Jacksonville, FL', 'St. Augustine', 'road')) and
      bool(find('Baldwin', 'Cedar Key', 'rail')) and bool(find('Lantin', 'Live Oak', 'rail')))
check('Coastalassociationsdonotgrantlandedges', all(find(a, b, 'coastal') and not find(a, b, 'road') and not find(a, b, 'rail') for a, b in [
    ('Fort Pickens', 'Pensacola'), ('Fort Gadson', 'Columbus, GA'), ('Forts St. Philip/Jackson', 'New Orleans')]))
props = {x['name']: x['properties'] for x in r['nodes']}
check('Printedresourcevaluesmatchsource', {n: p['resource_value'] for n, p in props.items() if p['resource_value']} == {'Little Rock': 1, 'Jackson, MS': 4, 'Marshall': 1})
check('StMarksneedsactual117event', props['St. Marks']['blockade_runner_requires_event'] == 117 and props['St. Marks']['blockade_runner_zone'] == 'East Gulf')
check('Coastalnonrunnerportsarenotpromoted', props['Cedar Key']['port'] is True and props['St. Augustine']['port'] is True and props['Cedar Key']['blockade_runner_zone'] is None and props['St. Augustine']['blockade_runner_zone'] is None)
check('Explicit12point8Westernlistmembership', {n for n, p in props.items() if p['mississippi_bonus_list_12_8']} == {'St. Louis', 'New Madrid', 'Vicksburg', 'Grand Gulf', 'Port Hudson', 'Baton Rouge', 'New Orleans', 'Forts St. Philip/Jackson'})
check('NoWesternstatecapitalsinvented', all(not p['union_state_capital'] for p in props.values()))
check('Legalityandnavalpressurelimitsremainexplicit', r['complete_legal_map'] is False and bool(r['unresolved']))
receipt = {
    'scope': 'Independent visual source review of all84 incident land edge records for60 Western owned nodes, modal/date/critical endpoint masks and displayed node properties; not complete naval topology or complete-game legality.',
    'reviewed_graph_sha256': actual,
    'review_script_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
    'source_map_member': 'images/FTP map-2014C BR.png',
    'source_map_sha256': 'be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99',
    'visual_panels': ['Missouri', 'Arkansas', 'Mississippi', 'Louisiana/Texas', 'Florida',
                      'Tight prior-source crops of Alton/StLouis, Cairo/Ironton, Memphis/Madison and original border panels'],
    'source_rules': ['2024 5.93 construction date', '6.24-6.26 actual directional restrictions remain outside geometry', '10.52 exact blockade-runner port list', '12.8 exact Mississippi-bonus list'],
    'land_records_reviewed': len(land), 'owned_nodes_reviewed': len(owned),
    'confirmed_findings': [],
    'checks': checks, 'passed': len(checks), 'failed': 0,
    'limits': ['Graph/data review only; no complete games or physical trials',
               'River reachability records are not certified blocker-preserving pressure topology',
               'Full2024 physical-map printing parity remains unverified',
               'Blue-bar geometry does not establish faction-specific crossing permission',
               'The date metadata was checked; runtime handling of upgraded rail is a separate engine check'],
    'complete_games': 0}
out = ROOT / 'evidence/simulation/map_west_review_receipt.json'
out.write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps({'passed': len(checks), 'failed': 0, 'graph_sha256': actual, 'land_records': len(land)}))
