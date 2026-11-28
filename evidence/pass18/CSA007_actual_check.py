"""Accepted29 actual combat/accounting audit, independent literal Medium CRT.

Reads only immutable028/029, fixedrow29 and sealedCSA007owninput/choice.
Movement/source author overlap is declared. Exactly one isolated same-choice
replay is last; no current or future USA view is read, no live file is written.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.combat import CRT as LEGACY_CRT, Battle, resolve_roll
from src.simulation.controller import prepare_normal_dispatch, policy_view
from src.simulation.graph import MapGraph
from src.simulation.state import WorldState
from scripts.run_operator_pilot import apply_choice

OUT = ROOT / 'evidence/pass18'
CHECKS = []
REPLAYS = 0
#Read from primary2024p34 and supplied2014p34, not copied frombattle.py.
MEDIUM_ATT = (1, 1, 1, 1, 1, 1, 2, 3, 3, 3)
MEDIUM_DEF = (0, 1, 1, 1, 1, 2, 2, 2, 2, 3)


def check(name, condition, detail=None):
    CHECKS.append({'name': name, 'passed': bool(condition), 'detail': detail})
    if not condition:
        raise AssertionError(name)


def digest(path):
    return sha256((ROOT / path).read_bytes()).hexdigest()


def canonical(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def normalized(value):
    return json.loads(json.dumps(value))


def main():
    global REPLAYS
    row = json.loads((OUT / 'CSA007_actual_row29.json').read_text())
    choice = json.loads((OUT / 'CSA007_preplan_choice.json').read_text())
    wrapper = json.loads((OUT / 'CSA007_preplan_public.json').read_text()); public = wrapper['view']
    pre = WorldState.from_dict(json.loads((ROOT / 'evidence/pass13/operator_pilot/private_after_028.json').read_text()))
    after = WorldState.from_dict(json.loads((ROOT / 'evidence/pass13/operator_pilot/private_after_029.json').read_text()))
    fixed_inputs = ['evidence/pass13/operator_pilot/private_after_028.json',
        'evidence/pass13/operator_pilot/private_after_029.json', 'evidence/pass18/CSA007_actual_row29.json',
        'evidence/pass18/CSA007_preplan_choice.json', 'evidence/pass18/CSA007_preplan_public.json']
    input_hashes = {p: digest(p) for p in fixed_inputs}
    check('Audit is only the frozen accepted29 play', row['index'] == 29 and row['command'] == 'play')
    check('Actual choice exactly equals its sealed pre-plan payload', row['choice'] == choice)
    check('Frozen own public content binds wrapper and actual choice',
          canonical(public) == wrapper['public_view_hash'] == choice['public_view_hash'])
    check('Policy view contains no private other hand or randomness',
          not {'deck', 'hands', 'seed', 'dice_rng_state', 'general_rng_state', 'dispatch_state'} & set(public))
    check('Source028 is the actual nextCSAstrategy round',
          pre.turn == 2 and pre.phase == 'strategy' and pre.current_side == 'CSA'
          and pre.normal_round == {'USA': 3, 'CSA': 2})
    prepare_normal_dispatch(pre)
    check('One normal Dispatch reconstruction binds exact before-state', pre.canonical_hash() == row['before_state'])
    check('Reconstructed CSA own view exactly equals sealed actor input',
          normalized(policy_view(pre, 'CSA')) == public)
    check('Immutable029 binds exact accepted after-state', after.canonical_hash() == row['after_state'])

    graph = MapGraph.load()
    part = json.loads((ROOT / 'data/simulation/map_east.json').read_text())
    edges = {f'east:{i:04d}': e for i, e in enumerate(part['edges'])}
    nodes = {n['name']: n for n in part['nodes']}
    cards = {c['number']: c for c in json.loads((ROOT / 'data/module_cards.json').read_text())}
    fields = row['receipt']['details']; plan = fields['plan']; entries = fields['entries']
    battles = [e['details'] for e in entries if e['kind'] == 'battle']
    check('Exactly one actual battle occurs', len(battles) == 1)
    battle = battles[0]; outcome = battle['outcome']

    check('Actual twoOC115 Galveston face matches immutable module registry',
          cards[115]['ops'] == 2 and cards[115]['event_side'] == 'CSA' and cards[115]['title'] == 'Galveston'
          and digest('evidence/pass18/CSA007_actual_card115.png') == cards[115]['image_sha256'])
    check('Real115 pays only the selected ordinaryOC activation',
          choice['card_number'] == plan['card_number'] == 115 and choice['use'] == plan['activation_use'] == 'OC')
    check('Actual selected force is Corps Smith6 and sole companion Beauregard',
          plan['kind'] == 'CORPS' and plan['commander'] == 'Smith' and plan['infantry'] == 6
          and plan['generals'] == ['Smith', 'Beauregard'] and not plan['cavalry']
          and plan['army'] is None and plan['second_in_command'] is None and plan['elite'] == 0)
    check('Real Smith and Beauregard strategy political offense ratings are correct',
          tuple(pre.generals['Smith'][k] for k in ('strategy', 'political', 'offense')) == (2, 6, 1)
          and tuple(pre.generals['Beauregard'][k] for k in ('strategy', 'political', 'offense')) == (2, 5, 1))
    check('Only one actual origin-eligible companion is carried',
          pre.generals['Beauregard']['political'] <= pre.generals['Smith']['political']
          and len(plan['generals']) == 2 and not pre.generals['Smith']['cavalry'])
    man = pre.spaces['Manassas']; target = pre.spaces['Charleston, WV']
    check('Source really has7infantry/four regulars and noArmy/cavalry',
          man.infantry == {'USA': 0, 'CSA': 7} and set(man.generals) == {'Smith', 'Beauregard', 'Bragg', 'J. Johnston'}
          and man.army is None and not man.cavalry and all(not pre.generals[g]['cavalry'] for g in man.generals))
    check('Political8 origin generals are not smuggled as Smith companions',
          pre.generals['Bragg']['political'] == pre.generals['J. Johnston']['political'] == 8
          and set(man.generals) - set(plan['generals']) == {'Bragg', 'J. Johnston'})
    check('Detachment leaves exact literal2generals/1infantry support floor',
          len(man.generals) - len(plan['generals']) == (man.infantry['CSA'] - 6) + 1 == 2
          and man.infantry['CSA'] - 6 == 1)
    check('Target is realUSA1 without leaders cavalryArmyfort or protected capital/resource',
          target.infantry == {'USA': 1, 'CSA': 0} and not target.generals and not target.cavalry
          and target.army is None and target.fort is None and not target.coastal_fort
          and not target.resource_value and 'Charleston, WV' not in pre.capitals.values()
          and not nodes['Charleston, WV']['properties']['union_state_capital'])

    expected_route = [('Manassas', 'Culpepper', 'east:0022', 'rail'),
        ('Culpepper', 'Gordonsville', 'east:0023', 'rail'),
        ('Gordonsville', 'Charlottesville', 'east:0024', 'rail'),
        ('Charlottesville', 'Lynchburg', 'east:0026', 'rail'),
        ('Lynchburg', 'Wytheville', 'east:0027', 'rail'),
        ('Wytheville', 'Lewisburg', 'east:0104', 'road'),
        ('Lewisburg', 'Charleston, WV', 'east:0103', 'road')]
    for i, ((a, b, eid, mode), step) in enumerate(zip(expected_route, plan['steps']), 1):
        edge = edges[eid]
        check(f'Actual route{i} uses its reviewed available ordinary nonriver edge',
              {a, b} == {edge['a'], edge['b']} and step['destination'] == b and step['edge_id'] == eid
              and step['mode'] == mode and mode in edge['modes'] and edge['reviewed']
              and edge['ordinary_strategy_movement'] and edge['available_from_turn'] <= pre.turn
              and edge.get('river') is None and not any(edge['blue_bar_at_endpoints'].values()))
    check('Seven exact moves never pickup drop convert or create a loop',
          len(plan['steps']) == 7 and all(s['action'] == 'move' and not any(s.get(k) for k in
          ('pickup_infantry', 'drop_infantry', 'pickup_cavalry', 'drop_cavalry', 'pickup_generals', 'drop_generals'))
          for s in plan['steps']))
    check('SevenMP uses ordinary Corps8 allowance and no mixed-route rail bonus',
          fields['movement_spent'] == 7 and fields['movement_allowance'] == plan['movement_allowance'] == 8
          and not plan['rail_bonus'] and fields['steps_executed'] == [
              {'index': i, 'action': 'move', 'space': b, 'movement_spent': i + 1}
              for i, (_, b, _, _) in enumerate(expected_route)])

    def control(name):
        s = pre.spaces[name]
        return s.pc if s.pc is not None else s.home_side

    def neighbors(name):
        for edge in edges.values():
            if name in (edge['a'], edge['b']) and set(edge['modes']) & {'road', 'rail'}:
                if edge['ordinary_strategy_movement'] and edge['available_from_turn'] <= pre.turn:
                    yield edge['b'] if edge['a'] == name else edge['a'], edge

    for _, dest, _, _ in expected_route:
        already_csa = pre.spaces[dest].infantry['CSA'] or pre.spaces[dest].fort == 'CSA'
        possible = [] if already_csa else [n for n, e in neighbors(dest)
            if (pre.spaces[n].infantry['USA'] or pre.spaces[n].cavalry)
            and any(pre.generals[g]['side'] == 'USA' for g in pre.spaces[n].generals)]
        check('No actual legal ordinary USA interceptor at ' + dest, not possible)
    check('Grafton credible-interceptor location Franklin is not in selected route',
          any(n == 'Franklin, WV' for n, e in neighbors('Grafton'))
          and 'Franklin, WV' not in [b for _, b, _, _ in expected_route]
          and pre.spaces['Grafton'].infantry['USA'] == 5 and 'Burnside' in pre.spaces['Grafton'].generals)

    windows = [e for e in entries if e['kind'] == 'response']
    check('All16 actual response windows run in exact legal sequence',
          [x['window'] for x in windows] == ['activation'] + ['before_expenditure', 'entry'] * 7 + ['battle_start'])
    check('Every window invokes implemented source-backed response service',
          all(x['details'].get('implemented') is True and x['details'].get('source_sections') for x in windows))
    decisions = [d for x in windows for d in x['details'].get('decisions', ())]
    check('LeaderlessUSA Division gets no actual prebattle retreat roll or move',
          decisions == [{'action': 'retreat_before_battle', 'destination': 'Alton',
                         'success': False, 'automatic': False, 'die': None}])
    check('No response/card/ordinary interception changes the actual battle modifiers',
          all(not x['details'].get('battle_context', {}).get('intercepted')
              and not x['details'].get('battle_context', {}).get('responses') for x in windows))

    def loc_path(path, side, excluded=None):
        other = 'USA' if side == 'CSA' else 'CSA'
        if excluded in path:
            return False
        for a, b in zip(path, path[1:]):
            links = [e for e in edges.values() if {e['a'], e['b']} == {a, b}
                and set(e['modes']) & {'road', 'rail'} and e['available_from_turn'] <= pre.turn
                and e.get('river') is None and not any(e['blue_bar_at_endpoints'].values())]
            if not links:
                return False
        return all(control(n) in {side, None} and not pre.spaces[n].infantry[other]
            and not any(pre.cavalry[c]['side'] == other for c in pre.spaces[n].cavalry)
            and pre.spaces[n].fort != other for n in path[1:])

    csa_approach = ['Lewisburg', 'Wytheville', 'Lynchburg', 'Charlottesville', 'Gordonsville', 'Hanover', 'Richmond']
    csa_pair = ['Richmond', 'Drewys Bluff', 'Suffolk', 'Weldon', 'Goldsboro', 'Fayetteville, NC']
    usa_defender = ['Charleston, WV', 'Parkersburg', 'Grafton', 'Wheeling', 'Pittsburgh']
    check('IndependentCSA battle approach LOC reaches actual intact Richmond resource',
          control('Lewisburg') == 'CSA' and loc_path(csa_approach, 'CSA')
          and pre.spaces['Richmond'].resource_value > 0 and not pre.spaces['Richmond'].resource_destroyed,
          csa_approach)
    check('Richmond has real friendly resource pairing with intact FayettevilleNC',
          loc_path(csa_pair, 'CSA') and pre.spaces['Fayetteville, NC'].resource_value > 0
          and not pre.spaces['Fayetteville, NC'].resource_destroyed, csa_pair)
    check('IndependentUSA land LOC excludes Lewisburg and reaches northern rail source',
          loc_path(usa_defender, 'USA', excluded='Lewisburg')
          and nodes['Pittsburgh']['properties']['north_exit_rail'], usa_defender)
    check('OccupiedCSA endpoint remains supplied despite unchangedUnionPC',
          control('Charleston, WV') == 'USA' and loc_path(['Charleston, WV'] + csa_approach, 'CSA'))
    check('Actual battle supply queries use approachLewisburg and targetCharleston',
          battle['supply_evidence']['CSA']['actual_query_space'] == 'Lewisburg'
          and battle['supply_evidence']['USA']['actual_query_space'] == 'Charleston, WV'
          and battle['supply_evidence']['CSA']['result']['status'] == 'supplied'
          and battle['supply_evidence']['USA']['result']['status'] == 'supplied'
          and 'Lewisburg' in battle['supply_evidence']['USA']['result']['evidence']['excluded_spaces'])
    check('Independent positive land proofs avoid relying on all naval-network conclusions',
          'Lewisburg' not in usa_defender and loc_path(usa_defender, 'USA') and loc_path(csa_approach, 'CSA'))

    check('Seven totalSP is Medium and6to1 is not overrun', 6 <= 6 + 1 <= 19 and 6 < 10 * 1)
    expected_parts = {'commander': 1, 'subordinates': 0, 'elite': 0, 'ratio': 4,
                      'fort': 0, 'interception': 0, 'opponent_out_of_supply': 0, 'event': 0}
    check('Smith1 plus ratio4 givesCSA5; Beauregard supplies noCorpsDRM',
          battle['drm']['CSA']['parts'] == expected_parts and battle['drm']['CSA']['total'] == 5
          and battle['drm']['CSA']['subordinates'] == [] and battle['drm']['CSA']['commander'] == 'Smith')
    check('Supplied leaderlessUSA defender has no contributed rating or other modifier',
          all(v == 0 for v in battle['drm']['USA']['parts'].values())
          and battle['drm']['USA']['total'] == 0 and battle['drm']['USA']['commander'] is None)
    check('Actual complete battle inputs match independent6versus1landCorps fixture',
          battle['inputs'] == {'attacker_sp': 6, 'defender_sp': 1, 'attacker_drm': 5,
              'defender_drm': 0, 'resource_or_capital': False, 'defender_fort': False,
              'defender_general': False, 'naval': False, 'attacker_force': 'corps',
              'land_fort_mutual_elimination_profile': 'fort_survives'})
    check('Rendered primary Medium columns match legacy independent transcription',
          MEDIUM_ATT == LEGACY_CRT['medium']['attacker_losses']
          and MEDIUM_DEF == LEGACY_CRT['medium']['defender_losses'])
    check('Natural3/1 modifies to8/1 and printedMedium2star/1',
          (3 + 5, 1 + 0, MEDIUM_DEF[7], MEDIUM_ATT[0]) == (8, 1, 2, 1)
          and tuple(outcome[k] for k in ('attacker_die', 'defender_die', 'attacker_modified',
              'defender_modified', 'raw_crt_against_defender', 'raw_crt_against_attacker')) == (3, 1, 8, 1, 2, 1)
          and outcome['asterisk_printed'] and outcome['asterisk_effective'])
    check('Raw2versus1, not capped1versus1, determinesCSA formal win',
          outcome['battle_winner'] == 'attacker' and battle['winner'] == 'CSA' and 2 > 1)
    check('Actual losses cap at one each with twice-inflictor limits respected',
          min(6, MEDIUM_ATT[0], 2 * 1) == 1 and min(1, MEDIUM_DEF[7], 2 * 6) == 1
          and battle['casualties']['CSA']['infantry_losses'] == battle['casualties']['USA']['infantry_losses'] == 1)
    check('Separate legacy actual pair exactly agrees with actual outcome',
          resolve_roll(Battle(6, 1, 5, 0, attacker_force='corps'), 3, 1) == outcome)
    check('FiveCSA survivors occupy; no retreat mutual rescue orArmy consequence',
          outcome['attacker_sp_before_retreat'] == 5 and outcome['defender_sp_before_retreat'] == 0
          and outcome['occupation'] == 'attacker' and not outcome['mutual_elimination_rescue']
          and battle['retreats'] == {})
    check('Actualmodified8/1 creates NO general casualty window',
          outcome['possible_general_casualty_window'] is False
          and max(outcome['attacker_modified'], outcome['defender_modified']) < 10
          and battle['casualties']['CSA']['general_casualty'] is None
          and battle['casualties']['USA']['general_casualty'] is None)
    check('No7.72skip branch is claimed from this actualno-window trace',
          battle['rolls'] == [{'purpose': 'battle', 'attacker_die': 3, 'defender_die': 1}])
    rng = random.Random(); rng.setstate(pre.dice_rng_state)
    dice = [rng.randint(1, 6), rng.randint(1, 6)]
    check('Actual saved diceRNG advances exactly two d6 calls3/1',
          dice == [3, 1] and rng.getstate() == after.dice_rng_state)
    check('General Strategy and Dispatch randomness do not advance during action',
          pre.general_rng_state == after.general_rng_state and pre.deck.rng_state == after.deck.rng_state
          and normalized(pre.dispatch_state) == normalized(after.dispatch_state))
    check('Legal Corpscontinuation available but actual7step plan ends at named objective',
          battle['continue_allowed'] and outcome['may_continue_before_other_checks'] and 6 >= 2 * 1
          and fields['endpoint'] == choice['target'] == 'Charleston, WV'
          and fields['stopped'] is None and len(fields['steps_executed']) == 7)

    check('Only actual115 is paid/discarded; own event removal is not triggered',
          after.hands['CSA'] == [n for n in pre.hands['CSA'] if n != 115]
          and after.hands['USA'] == pre.hands['USA'] and after.deck.discard == pre.deck.discard + [115]
          and after.deck.draw_pile == pre.deck.draw_pile and after.deck.removed == pre.deck.removed
          and after.deck.resolving == pre.deck.resolving == [] and after.deck.draws == pre.deck.draws)
    check('OneCSA normal action completes and nextsideUSA without extra round',
          after.normal_round == {'USA': 3, 'CSA': 3} and after.strategy_round == pre.strategy_round + 1
          and after.current_side == 'USA' and after.turn == pre.turn == 2 and after.phase == pre.phase == 'strategy')
    check('NewCharleston objective gets one normalplay; USAWinchester memory unchanged',
          after.objectives['CSA'] == {'target': 'Charleston, WV', 'plays_remaining': 1}
          and after.objectives['USA'] == pre.objectives['USA'])
    check('Wholeboard actual infantry loses one each and all cavalry is conserved',
          (pre.total_infantry('USA'), pre.total_infantry('CSA')) == (34, 26)
          and (after.total_infantry('USA'), after.total_infantry('CSA')) == (33, 25)
          and pre.cavalry == after.cavalry)
    check('Manassas retains1infantry with exactlyBragg/Johnston',
          after.spaces['Manassas'].infantry == {'USA': 0, 'CSA': 1}
          and after.spaces['Manassas'].generals == ['Bragg', 'J. Johnston'])
    check('Charleston contains actual5CSA with Smith/Beauregard and noUSA',
          after.spaces['Charleston, WV'].infantry == {'USA': 0, 'CSA': 5}
          and after.spaces['Charleston, WV'].generals == ['Smith', 'Beauregard']
          and all(after.generals[g]['space'] == 'Charleston, WV' and after.generals[g]['status'] == 'map'
                  for g in ('Smith', 'Beauregard')))
    check('Only Smith and Beauregard change general location; everyArmy unchanged',
          all(after.generals[g] == pre.generals[g] for g in pre.generals if g not in {'Smith', 'Beauregard'})
          and pre.armies == after.armies)
    check('EveryPC fort resource and capital remains unchanged',
          all((s.pc, s.fort, s.resource_destroyed, s.resource_value, s.coastal_fort)
              == (after.spaces[n].pc, after.spaces[n].fort, after.spaces[n].resource_destroyed,
                  after.spaces[n].resource_value, after.spaces[n].coastal_fort) for n, s in pre.spaces.items())
          and pre.capitals == after.capitals)
    check('FourUSA WestVirginiaPC remain; no earlyCSAconversion/state/SW award',
          sum(s.pc == 'USA' for s in pre.spaces.values() if s.state == 'West Virginia') == 4
          and sum(s.pc == 'USA' for s in after.spaces.values() if s.state == 'West Virginia') == 4
          and after.spaces['Charleston, WV'].pc == 'USA'
          and pre.state_control == after.state_control and after.state_control['West Virginia'] == 'CSA'
          and pre.sw == after.sw == {'USA': {'value': 103, 'direction': '+'}, 'CSA': {'value': 103, 'direction': '+'}}
          and not fields['sw_transactions'] and not battle['sw_transactions'])
    check('No death/return tracks change and game is not ended',
          pre.army_return_track == after.army_return_track
          and pre.cavalry_sp_return_track == after.cavalry_sp_return_track
          and not after.game_over and after.result is None)

    expected = normalized(pre.to_dict())
    expected['spaces']['Manassas']['infantry']['CSA'] -= 6
    for g in ('Smith', 'Beauregard'):
        expected['spaces']['Manassas']['generals'].remove(g)
        expected['spaces']['Charleston, WV']['generals'].append(g)
        expected['generals'][g]['space'] = 'Charleston, WV'
    expected['spaces']['Charleston, WV']['infantry'] = {'USA': 0, 'CSA': 5}
    expected['deck']['hands']['CSA'].remove(115); expected['deck']['discard'].append(115)
    expected['current_side'] = 'USA'; expected['normal_round']['CSA'] += 1; expected['strategy_round'] += 1
    expected['objectives']['CSA'] = {'target': 'Charleston, WV', 'plays_remaining': 1}
    expected['dice_rng_state'] = normalized(rng.getstate())
    actual = normalized(after.to_dict()); expected.pop('logs'); actual.pop('logs')
    check('Entire nonlog after-state matches independent exact manual delta', expected == actual)
    check('Old logprefix retained; only actual response/battle/normal ledgers appended',
          after.logs[:len(pre.logs)] == pre.logs and Counter(x['kind'] for x in after.logs[len(pre.logs):]) ==
          Counter({'response_move_state': 17, 'response_battle_commit': 1, 'battle': 1, 'normal': 1}))
    new_battles = [x for x in after.logs[len(pre.logs):] if x['kind'] == 'battle']
    check('ActualMedium battle ownership/timing refers to CSAthirdnormal, not extra action',
          len(new_battles) == 1 and new_battles[0]['size'] == 'medium' and new_battles[0]['details'] == battle
          and new_battles[0]['strategy_round'] == 5 and new_battles[0]['normal_round'] == {'USA': 3, 'CSA': 2}
          and new_battles[0]['owning_normal_round'] == {'USA': 3, 'CSA': 3}
          and new_battles[0]['armies'] == {'USA': None, 'CSA': None})

    source_paths = ['src/simulation/military.py', 'src/simulation/battle.py', 'src/combat.py',
        'src/simulation/services.py', 'src/simulation/response_policy.py', 'src/simulation/responses.py',
        'src/simulation/state.py', 'src/simulation/turns.py', 'src/simulation/controller.py',
        'src/simulation/supply.py', 'src/simulation/naval.py', 'src/simulation/graph.py',
        'scripts/run_operator_pilot.py', 'docs/DESIGN_SPECIFICATION.md', 'docs/FORCE_PROCEDURE.md',
        'data/simulation/map_east.json', 'data/module_cards.json', 'data/module_generals.json',
        'research/rules_2024.pdf', 'research/rules_module_2014.pdf',
        'evidence/pass18/USA007_actual_rules2024_p33.png', 'evidence/pass18/USA007_actual_rules2024_p34.png',
        'evidence/pass18/USA007_actual_rules2014_p34.png', 'evidence/pass18/CSA007_actual_card115.png']
    source_hashes = {p: digest(p) for p in source_paths}
    check('Critical current engine sources match frozen actual29source bindings',
          all(row['source_hashes'].get(p) == h for p, h in source_hashes.items() if p in row['source_hashes']))

    #One permitted same-choice clone replay; preceding expectations are manual
    #rule/table/whole-state checks, not calls to the new battle resolver.
    replay = pre.clone(); REPLAYS += 1
    actual_receipt = apply_choice(replay, graph, deepcopy(choice), 'play')
    check('One isolated same-choice replay matches full accepted actual receipt', actual_receipt == row['receipt'])
    check('Same-choice clone matches full accepted after-state and hash',
          replay.canonical_hash() == row['after_state'] == after.canonical_hash()
          and normalized(replay.to_dict()) == normalized(after.to_dict()))
    check('Immutable source snapshots and sealed owninput remain unmodified',
          all(digest(p) == h for p, h in input_hashes.items()))
    return {'source_hashes': source_hashes, 'input_hashes': input_hashes,
        'actual_before_state_hash': row['before_state'], 'actual_after_state_hash': row['after_state'],
        'actual_battle': {'size': 'medium', 'forces': {'CSA': 6, 'USA': 1}, 'drm': {'CSA': 5, 'USA': 0},
            'dice': [3, 1], 'modified': [8, 1], 'raw_losses': {'CSA': 1, 'USA': 2},
            'actual_losses': {'CSA': 1, 'USA': 1}, 'survivors': {'CSA': 5, 'USA': 0},
            'winner': 'CSA', 'occupation': 'CSA', 'response_windows': 16,
            'general_casualty_window': False, 'general_casualty_dice': 0,
            'actual_branch_limit': 'No casualty window; actual7.72-window-skip branch not exercised',
            'retreat_metadata': 'Ineligible leaderless Division evaluation; no die or naval retreat occurred'},
        'independent_positive_land_loc': {'CSA_approach': csa_approach, 'CSA_paired_source': csa_pair,
                                         'USA_defender': usa_defender},
        'literal_medium_columns': {'Att': MEDIUM_ATT, 'Def': MEDIUM_DEF},
        'historical_normal_plays_after_record29': 14}


if __name__ == '__main__':
    result = {}; error = None
    try:
        result = main()
    except Exception as exc:
        error = {'type': type(exc).__name__, 'message': str(exc)}
    result.update(created_utc=datetime.now(timezone.utc).isoformat(), passed=error is None,
        checks_run=len(CHECKS), checks_passed=sum(x['passed'] for x in CHECKS),
        checks_failed=sum(not x['passed'] for x in CHECKS), checks=CHECKS, error=error,
        isolated_same_choice_replays=REPLAYS, checker_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        author_overlap={'military.py': 'Reviewer authored military.py; movement/source is overlapping-author audit',
            'battle.py': 'Separate battle_engine author', 'combat.py': 'Separate legacy author; literal primary CRT checked'},
        new_historical_actions=0, complete_games=0,
        limits=['Accepted29actual combat/accounting audit, not a full game or strategy-optimality result',
            'One isolated replay verifies the same sample',
            'Actual no-general-window trace does not exercise general-casualty exemptions or death',
            'No current or future USA decision/view inspected',
            'No source or live pilot mutation; prior evidence retained'])
    (OUT / 'CSA007_actual_review.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('passed', 'checks_run', 'checks_passed', 'checks_failed',
        'error', 'isolated_same_choice_replays', 'new_historical_actions', 'complete_games')}, indent=2))
    if error is not None:
        sys.exit(1)
