"""Independent minimal nonbattle-loss and actual37/38 phase audit.

No author tests are imported. Old source is compiled into an isolated memory
module to reproduce the preserved atomic halt. Only clones/constructed fixture
effects run, plus one exact actual37/38 replay chain; no live pilot is changed.
"""
from collections import Counter, deque
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import types
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.simulation import battle
from src.simulation.graph import MapGraph
from src.simulation.phase_actions import resolve_attrition_with_choices
from src.simulation.runner import attach_known_map_properties
from src.simulation.services import RulesServices
from src.simulation.state import new_1861_state, WorldState, RulesBlocked
from scripts.run_operator_pilot import apply_choice

OUT = ROOT / 'evidence/pass21'
CHECKS = []
REPLAY_CHAINS = 0
EXPECTED_SOURCE = 'cc4efe714ee2aa4b3372a9120ca2af0436474b9cc2dc825200b6bea6afff665c'


def digest(path):
    return sha256((ROOT / path).read_bytes()).hexdigest()


def normalized(value):
    return json.loads(json.dumps(value))


def check(name, condition, detail=None):
    CHECKS.append({'name': name, 'passed': bool(condition), 'detail': detail})
    if not condition:
        raise AssertionError(name)


def fixture():
    s = new_1861_state(211)
    for space in s.spaces.values():
        space.infantry = {'USA': 0, 'CSA': 0}; space.generals = []
        space.army = None; space.cavalry = []
    s.armies = {}; s.cavalry = {}
    for g in s.generals.values():
        g.update(status='future', space=None, revealed=False)
    return s


def general(s, name, space):
    s.generals[name].update(status='map', space=space, revealed=True)
    s.spaces[space].generals.append(name)


def army_fixture(names, infantry):
    s = fixture(); space = 'Cincinnati'; marker = 'Army of the Potomac'
    for g in names:
        general(s, g, space)
    s.spaces[space].infantry['USA'] = infantry; s.spaces[space].army = marker
    s.armies[marker] = {'side': 'USA', 'space': space, 'commander': 'McDowell',
        'subordinates': [g for g in names if g != 'McDowell'], 'cavalry': [], 'elite': 0}
    s.validate(); return s


def main():
    global REPLAY_CHAINS
    check('Bind current minimal fix source', digest('src/simulation/battle.py') == EXPECTED_SOURCE)
    paths = ['evidence/pass13/operator_pilot/private_after_036.json',
        'evidence/pass13/operator_pilot/private_after_037.json',
        'evidence/pass13/operator_pilot/private_after_038.json',
        'evidence/pass13/operator_pilot/halt_037.json',
        'evidence/pass13/operator_pilot/SUMMER_END_attrition.json',
        'evidence/pass21/independent_actual_rows37_38.json',
        'evidence/pass21/battle_before.py']
    fixed_hashes = {p: digest(p) for p in paths}
    before = WorldState.from_dict(json.loads((ROOT / paths[0]).read_text()))
    actual37 = WorldState.from_dict(json.loads((ROOT / paths[1]).read_text()))
    actual38 = WorldState.from_dict(json.loads((ROOT / paths[2]).read_text()))
    halt = json.loads((ROOT / paths[3]).read_text())
    rows = json.loads((ROOT / paths[5]).read_text()); r37, r38 = rows
    graph = MapGraph.load()
    check('Immutable036 is exact recorded halted attrition state',
          before.canonical_hash() == halt['before_state'] == r37['before_state']
          == 'e13f4cfd0d9749b296851ccde42985cf1a61501bbc82eccdf4f68bc0590548c9'
          and before.phase == 'attrition' and before.turn == 2 and not any(before.hands.values()))
    check('Halted exact choice is preserved on successful37resumption', halt['choice'] == r37['choice'])
    check('Recorded error is irrelevant tied Grafton battle command',
          halt['error']['subsystem'] == 'battle_commander'
          and set(halt['error']['details']['choices']) == {'Burnside', 'Buell'}
          and before.spaces['Grafton'].infantry['USA'] == 5
          and before.generals['Burnside']['political'] == before.generals['Buell']['political'] == 6)

    #No bytecode/source artifact: isolated compiled copy retains old relative
    #imports but never replaces the current battle module.
    old_name = 'src.simulation._independent_old_battle'
    old = types.ModuleType(old_name); old.__package__ = 'src.simulation'
    old.__file__ = str(ROOT / 'evidence/pass21/battle_before.py')
    sys.modules[old_name] = old
    exec(compile((ROOT / 'evidence/pass21/battle_before.py').read_text(), old.__file__, 'exec'), old.__dict__)
    check('Preserved before source has exact pre-fix hash', digest('evidence/pass21/battle_before.py') ==
          'c5d6e475df9cd8784c541440bf4af9daf47e7ec419f04a7b2f16c5a8472e8797')
    failing = before.clone(); failure = None; old_services = RulesServices(failing, graph, local_connectivity_complete=True)
    try:
        with patch.object(battle, 'apply_force_loss', old.apply_force_loss):
            resolve_attrition_with_choices(failing, old_services.supply)
    except RulesBlocked as exc:
        failure = exc
    finally:
        sys.modules.pop(old_name, None)
    check('Old whole-phase clone reproduces actual commander blocker',
          failure is not None and failure.subsystem == 'battle_commander')
    check('Old failed phase leaves full supplied input exactly unchanged',
          normalized(failing.to_dict()) == normalized(before.to_dict()))

    current = before.clone(); prior = normalized(current.to_dict())
    receipt = battle.apply_force_loss(current, 'USA', 'Grafton', 1, cause='independent9.1 source fixture')
    expected = deepcopy(prior); expected['spaces']['Grafton']['infantry']['USA'] -= 1
    check('Fixed exact Grafton loss needs no combat command and changes only one actual infantry',
          normalized(current.to_dict()) == expected and receipt['infantry_losses'] == 1 and not receipt['cavalry_losses'])
    current.validate()
    combat_block = None
    try:
        battle.defending_formation(current, 'USA', 'Grafton')
    except RulesBlocked as exc:
        combat_block = exc
    check('Genuine combat highestP tie still requires actual owner choice',
          combat_block is not None and combat_block.subsystem == 'battle_commander')
    explicit = battle.defending_formation(current, 'USA', 'Grafton', commander='Buell')
    check('Actual explicit combat tie choice still names whole source force',
          explicit['commander'] == 'Buell' and explicit['infantry'] == 4
          and set(explicit['generals']) == {'Burnside', 'Buell'})

    cav = before.clone(); cav_before = normalized(cav.to_dict())
    check('Actual Richmond cavalry fixture is one infantry plus realStuartSP',
          cav.spaces['Richmond'].infantry['CSA'] == 1 and cav.spaces['Richmond'].cavalry == ['Stuart']
          and cav.cavalry['Stuart']['sp'] == 1)
    missing = None
    try:
        battle.apply_force_loss(cav, 'CSA', 'Richmond', 2)
    except RulesBlocked as exc:
        missing = exc
    check('Physical cavalry loss allocation remains required before mutation',
          missing is not None and missing.subsystem == 'casualty_choice' and normalized(cav.to_dict()) == cav_before)
    invalid = False
    try:
        battle.apply_force_loss(cav, 'CSA', 'Richmond', 3)
    except ValueError:
        invalid = True
    check('Cannot remove more realSP than present; input remains intact', invalid and normalized(cav.to_dict()) == cav_before)
    chosen = battle.apply_force_loss(cav, 'CSA', 'Richmond', 2, cavalry_losses=('Stuart',), cause='independent allocated loss')
    check('Explicit cavalry allocation removes realinfantry and linked brigade/general',
          chosen['infantry_losses'] == 1 and chosen['cavalry_losses'] == ['Stuart']
          and cav.spaces['Richmond'].infantry['CSA'] == 0 and not cav.spaces['Richmond'].cavalry
          and 'Stuart' not in cav.cavalry and cav.generals['Stuart']['status'] == 'returning'
          and cav.generals['Stuart']['return_turn'] == before.turn + 3)
    check('Ordinary cavalry loss invents no killed-general replacementSP orSW',
          cav.cavalry_sp_return_track == before.cavalry_sp_return_track and cav.sw == before.sw)
    cav.validate()

    dense = fixture(); dense.phase = 'attrition'; dense.spaces['Grafton'].infantry['USA'] = 3
    for name in ('Burnside', 'Buell', 'Pope', 'Rosecrans'):
        general(dense, name, 'Grafton')
    dense.validate(); original = normalized(dense.to_dict()); material = None
    try:
        resolve_attrition_with_choices(dense, lambda *_: True, excess_selector=None)
    except RulesBlocked as exc:
        material = exc
    check('Actual excess-general chooser remains material and phase is atomic',
          material is not None and material.subsystem == 'battle_organization'
          and normalized(dense.to_dict()) == original)
    choice_calls = []
    def excess(view, side, eligible, count):
        choice_calls.append({'viewer': tuple(view['objectives']), 'affected': side, 'eligible': eligible, 'count': count})
        return ('Pope',)
    resolve_attrition_with_choices(dense, lambda *_: True, excess_selector=excess)
    check('Enemy actual excess choice removes exactly one legal regular after SP loss',
          len(choice_calls) == 1 and choice_calls[0]['viewer'] == ('CSA',)
          and choice_calls[0]['affected'] == 'USA' and choice_calls[0]['count'] == 1
          and set(choice_calls[0]['eligible']) == {'Burnside', 'Buell', 'Pope', 'Rosecrans'}
          and dense.spaces['Grafton'].infantry['USA'] == 2 and len(dense.spaces['Grafton'].generals) == 3
          and dense.generals['Pope']['status'] == 'returning')

    army = army_fixture(('McDowell', 'McClellan', 'Burnside', 'Buell', 'Pope'), 2)
    protection = []
    def pick_army(view, side, eligible, count):
        protection.append((eligible, count)); return ('Pope',)
    battle.apply_force_loss(army, 'USA', 'Cincinnati', 1, context={'choose_excess_generals': pick_army})
    check('Army excess removal protects realcommander and highestnoncommander',
          len(protection) == 1 and protection[0][1] == 1
          and set(protection[0][0]) == {'Burnside', 'Buell', 'Pope'}
          and army.armies['Army of the Potomac']['commander'] == 'McDowell'
          and 'McClellan' in army.armies['Army of the Potomac']['subordinates']
          and army.generals['Pope']['status'] == 'returning'
          and army.spaces['Cincinnati'].infantry['USA'] == 1)
    army.validate()
    last = army_fixture(('McDowell',), 1); last.sw['USA'] = {'value': 100, 'direction': '-'}
    gone = battle.apply_force_loss(last, 'USA', 'Cincinnati', 1, cause='independent lastArmySP fixture')
    check('Actual lastArmySP still removes marker and returns realgeneral/marker',
          not last.armies and last.spaces['Cincinnati'].army is None
          and last.army_return_track[0]['name'] == 'Army of the Potomac'
          and last.army_return_track[0]['return_turn'] == last.turn + 1
          and last.generals['McDowell']['status'] == 'returning')
    check('LastArmySP still charges real10USA SW and no bonusSP',
          last.sw['USA'] == {'value': 90, 'direction': '-'}
          and gone['sw_transactions'][0]['base'] == -10 and last.spaces['Cincinnati'].infantry['USA'] == 0)
    last.validate()

    all_nodes = {}; all_edges = []
    for region in ('east', 'center', 'west'):
        part = json.loads((ROOT / f'data/simulation/map_{region}.json').read_text())
        all_nodes.update({n['name']: n for n in part['nodes']}); all_edges.extend(part['edges'])
    def control(s, name):
        p = s.spaces[name]; return p.pc if p.pc is not None else p.home_side
    def positive_path(start, goal, side):
        q = deque([(start, [start])]); seen = {start}; other = 'CSA' if side == 'USA' else 'USA'
        while q:
            here, route = q.popleft()
            if goal(here): return route
            for e in all_edges:
                if here not in (e['a'], e['b']) or not set(e['modes']) & {'road', 'rail'}: continue
                if not e['reviewed'] or e['available_from_turn'] > before.turn or e.get('river') is not None: continue
                if any(e['blue_bar_at_endpoints'].values()): continue
                dest = e['b'] if here == e['a'] else e['a']; s = before.spaces[dest]
                if dest in seen or control(before, dest) not in {side, None} or s.infantry[other] or s.fort == other: continue
                if any(before.cavalry[c]['side'] == other for c in s.cavalry): continue
                seen.add(dest); q.append((dest, route + [dest]))
        return None
    paths_loc = {}
    material_sites = [('USA', 'Grafton'), ('USA', 'Urbana'), ('USA', 'Washington, DC'), ('USA', 'Winchester, VA')]
    for side, name in material_sites:
        path = positive_path(name, lambda n: bool(all_nodes[n]['properties'].get('north_exit_rail')), side)
        paths_loc[name] = path
        check('Independent positive landLOC for material forage screen ' + name, bool(path), path)
    csa_path = positive_path('Charleston, WV', lambda n: n == 'Richmond', 'CSA')
    paired = positive_path('Richmond', lambda n: n == 'Fayetteville, NC', 'CSA')
    paths_loc['Charleston, WV'] = csa_path; paths_loc['CSA_paired_source'] = paired
    check('Independent Charleston landLOC and realRichmond/Fayetteville resourcepair',
          bool(csa_path) and bool(paired) and all(before.spaces[n].resource_value > 0
          and not before.spaces[n].resource_destroyed for n in ('Richmond', 'Fayetteville, NC')), paths_loc)
    expected_losses = {('CSA', 'Charleston, WV'): (5, 4), ('USA', 'Grafton'): (5, 4),
        ('USA', 'Urbana'): (4, 3), ('USA', 'Washington, DC'): (5, 4),
        ('USA', 'Winchester, VA'): (5, 4), ('USA', 'Zanesville'): (3, 2)}
    candidates = {}
    for name, space in before.spaces.items():
        for side in ('USA', 'CSA'):
            sp = space.infantry[side] + sum(before.cavalry[c]['sp'] for c in space.cavalry if before.cavalry[c]['side'] == side)
            if sp > 2: candidates[side, name] = sp
    check('Entire036 board independently has only the six3to6SPattrition stacks',
          candidates == {k: v[0] for k, v in expected_losses.items()})
    expected_state = normalized(before.to_dict())
    for (side, name), (start, end) in expected_losses.items():
        check('Actual9.1 normal loss exactlyone at ' + name, before.spaces[name].infantry[side] == start and end == start - 1)
        expected_state['spaces'][name]['infantry'][side] -= 1
    actual_state = normalized(actual37.to_dict()); expected_state['phase'] = 'turn_end'
    expected_state.pop('logs'); actual_state.pop('logs')
    check('Actual37 whole nonlog state is exactly sixinfantry losses plusphaseadvance', expected_state == actual_state)
    check('Actual037 afterhash binds recorded37 receipt', actual37.canonical_hash() == r37['after_state'])
    details = r37['receipt']['details']; losses = details['losses']
    check('Actual37 receipt has only six literal9.1 losses and no forage',
          {(x['side'], x['space']): (x['initial_sp'], x['final_sp']) for x in losses} == expected_losses
          and all(x['normal_loss'] == 1 and x['forage_loss'] == 0 for x in losses))
    check('Zanesville3to2needs no material9.2query; five other proofspositive',
          next(x for x in losses if x['space'] == 'Zanesville')['supply'] == 'immaterial: new strength at most2'
          and len(details['supply_checks']) == 5
          and all(x['result']['status'] == 'supplied' for x in details['supply_checks']))
    check('No Valley/coastal exemption used and Valley notallCSAcontrolled',
          not details['valley_used'] and details['valley_space'] is None
          and details['coastal_forage_exempt'] is None and before.control_of('Winchester, VA') == 'USA')
    check('Attrition retains all realgenerals/Armies/cavalry/PC/SW/cards/RNG',
          before.generals == actual37.generals and before.armies == actual37.armies and before.cavalry == actual37.cavalry
          and before.sw == actual37.sw and normalized(before.to_dict()['deck']) == normalized(actual37.to_dict()['deck'])
          and before.dice_rng_state == actual37.dice_rng_state and before.general_rng_state == actual37.general_rng_state
          and normalized(before.dispatch_state) == normalized(actual37.dispatch_state))
    check('Attrition actualtotals becomeUSA28/CSA24infantry withStuart retained',
          actual37.total_infantry('USA') == 28 and actual37.total_infantry('CSA') == 24
          and 'Stuart' in actual37.cavalry)
    check('Only one actualphase37completionlog is appended',
          actual37.logs[:len(before.logs)] == before.logs
          and Counter(x['kind'] for x in actual37.logs[len(before.logs):]) == Counter({'phase_complete': 1}))

    exp38 = normalized(actual37.to_dict()); act38 = normalized(actual38.to_dict())
    exp38['turn'] = 3; exp38['phase'] = 'reinforcement_B_USA'; exp38.pop('logs'); act38.pop('logs')
    check('Actual38 only advances Summer2toFall3 and correctskipAphase', exp38 == act38)
    check('Actual38 hashes and receipt say1861continues rather than completedgame',
          actual37.canonical_hash() == r38['before_state'] and actual38.canonical_hash() == r38['after_state']
          and r38['receipt']['action_id'] == '1861-turn-continues'
          and actual38.scenario == '1861' and not actual38.game_over and actual38.result is None)
    check('Both actualhandsremainempty; no arrivals/draw/normal action grantedbyturnend',
          not any(actual38.hands.values()) and actual38.normal_round == before.normal_round == {'USA': 4, 'CSA': 5}
          and actual38.strategy_round == before.strategy_round == 9 and actual38.spaces == actual37.spaces)
    check('Only one actualphase38completionlog is appended',
          actual38.logs[:len(actual37.logs)] == actual37.logs
          and Counter(x['kind'] for x in actual38.logs[len(actual37.logs):]) == Counter({'phase_complete': 1}))

    replay = before.clone(); REPLAY_CHAINS += 1
    for row, expected in ((r37, actual37), (r38, actual38)):
        receipt = apply_choice(replay, graph, deepcopy(row['choice']), 'phase')
        check('Exact same-phase replay receipt and entire state at ' + str(row['index']),
              receipt == row['receipt'] and replay.canonical_hash() == row['after_state']
              and normalized(replay.to_dict()) == normalized(expected.to_dict()))
    check('All source/immutable evidence inputs remain unchanged',
          digest('src/simulation/battle.py') == EXPECTED_SOURCE
          and all(digest(p) == h for p, h in fixed_hashes.items()))
    source_paths = ['src/simulation/battle.py', 'src/simulation/phase_actions.py', 'src/simulation/turns.py',
        'src/simulation/state.py', 'src/simulation/services.py', 'src/simulation/administration.py',
        'src/simulation/supply.py', 'src/simulation/military.py', 'research/rules_2024.pdf']
    return {'source_hashes': {p: digest(p) for p in source_paths}, 'input_hashes': fixed_hashes,
        'independent_positive_land_paths': paths_loc,
        'actual_attrition_losses': [{'side': k[0], 'space': k[1], 'before': v[0], 'after': v[1]} for k, v in expected_losses.items()],
        'actual37_after_hash': r37['after_state'], 'actual38_after_hash': r38['after_state'],
        'old_failure_atomic': True, 'constructed_guard_fixtures_not_historical_games': True}


if __name__ == '__main__':
    result = {}; error = None
    try:
        result = main()
    except Exception as exc:
        error = {'type': type(exc).__name__, 'message': str(exc)}
    result.update(created_utc=datetime.now(timezone.utc).isoformat(), passed=error is None,
        checks_run=len(CHECKS), checks_passed=sum(x['passed'] for x in CHECKS), checks_failed=sum(not x['passed'] for x in CHECKS),
        checks=CHECKS, error=error, isolated_phase_chain_replays=REPLAY_CHAINS,
        checker_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        author_overlap={'military.py': 'Reviewer authored military source; not used for attrition-loss expectations',
            'battle.py/apply_force_loss': 'Different battle_engine author; new helper fix independently reviewed'},
        new_historical_actions=0, completed_games=0,
        limits=['Bounded nonbattle allocation/actualSummer attrition and turn-end audit',
            'Same recorded phases replayed on a clone; no new sample or game',
            'No broad full-suite rerun or full-game strength evidence',
            'Constructed safeguards are local component fixtures, not whole legal game histories'])
    (OUT / 'independent_nonbattle_review.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('passed', 'checks_run', 'checks_passed', 'checks_failed',
        'error', 'isolated_phase_chain_replays', 'new_historical_actions', 'completed_games')}, indent=2))
    if error is not None:
        sys.exit(1)
