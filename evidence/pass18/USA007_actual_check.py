"""Independent primary-rule/accounting audit of accepted record28 only.

The literal Medium CRT is transcribed from rendered2024/2014p34, separately
compared with legacy combat.py. I authored military.py, but not battle.py or
combat.py: movement/source overlap is declared. One isolated exact-choice
replay is last; it is not another play or game. No current/future view is read.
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
    row = json.loads((OUT / 'USA007_actual_row28.json').read_text())
    choice = json.loads((OUT / 'USA007_preplan_choice.json').read_text())
    wrapper = json.loads((OUT / 'USA007_preplan_public.json').read_text())
    public = wrapper['view']
    raw_pre = json.loads((ROOT / 'evidence/pass13/operator_pilot/private_after_027.json').read_text())
    raw_after = json.loads((ROOT / 'evidence/pass13/operator_pilot/private_after_028.json').read_text())
    pre = WorldState.from_dict(raw_pre); after = WorldState.from_dict(raw_after)
    frozen_hashes = {str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in (
        ROOT / 'evidence/pass13/operator_pilot/private_after_027.json',
        ROOT / 'evidence/pass13/operator_pilot/private_after_028.json',
        OUT / 'USA007_actual_row28.json', OUT / 'USA007_preplan_choice.json',
        OUT / 'USA007_preplan_public.json')}

    check('Only fixed accepted record28 is audited', row['index'] == 28 and row['command'] == 'play')
    check('Frozen actual choice equals pre-reviewed own choice', row['choice'] == choice)
    check('Frozen own-public wrapper binds the actual choice',
          canonical(public) == wrapper['public_view_hash'] == choice['public_view_hash'])
    check('Frozen public policy input excludes private deck and randomness',
          not {'deck', 'hands', 'dice_rng_state', 'general_rng_state', 'seed', 'dispatch_state'} & set(public))
    check('Post027 source is the actual preceding accepted state',
          pre.current_side == 'USA' and pre.turn == 2 and pre.phase == 'strategy'
          and pre.normal_round == {'USA': 2, 'CSA': 2})
    prepare_normal_dispatch(pre)
    check('One normal Dispatch reconstruction matches exact row28 before-state', pre.canonical_hash() == row['before_state'])
    check('Reconstructed own public input exactly matches frozen actor view',
          normalized(policy_view(pre, 'USA')) == public)
    check('Accepted after snapshot binds exact row28 after-state', after.canonical_hash() == row['after_state'])

    graph = MapGraph.load()
    part = json.loads((ROOT / 'data/simulation/map_east.json').read_text())
    edges = {f'east:{i:04d}': e for i, e in enumerate(part['edges'])}
    nodes = {n['name']: n for n in part['nodes']}
    cards = {c['number']: c for c in json.loads((ROOT / 'data/module_cards.json').read_text())}
    fields = row['receipt']['details']; plan = fields['plan']
    entries = fields['entries']; battles = [e['details'] for e in entries if e['kind'] == 'battle']
    check('Exactly one actual battle entry', len(battles) == 1)
    battle = battles[0]; outcome = battle['outcome']

    check('Real two-OC card13 face and registry agree',
          cards[13]['ops'] == 2 and cards[13]['event_side'] == 'CSA'
          and cards[13]['title'] == 'Missouri Guerrilla Raids'
          and digest('evidence/pass18/USA007_actual_card13.png') == cards[13]['image_sha256'])
    check('Actual13 is OC and does not implement its enemy event',
          choice['card_number'] == plan['card_number'] == 13 and choice['use'] == plan['activation_use'] == 'OC')
    check('Six real infantry and only Pope are selected as Corps',
          plan['kind'] == 'CORPS' and plan['commander'] == 'Pope' and plan['infantry'] == 6
          and plan['generals'] == ['Pope'] and not plan['cavalry'] and plan['army'] is None and plan['elite'] == 0)
    check('Pope actual strategy/offense/political ratings are2/1/4',
          tuple(pre.generals['Pope'][k] for k in ('strategy', 'offense', 'political')) == (2, 1, 4))
    dc = pre.spaces['Washington, DC']; win = pre.spaces['Winchester, VA']
    source_army = pre.armies[dc.army]
    check('Source actually has eleven infantry and six generals in its Army',
          dc.infantry['USA'] == 11 and len(dc.generals) == 6 and dc.fort == 'USA'
          and source_army['commander'] == 'McDowell' and 'Pope' in source_army['subordinates'])
    check('Pope detachment retains commander and unique highestP McClellan',
          max((g for g in dc.generals if g != source_army['commander']),
              key=lambda g: pre.generals[g]['political']) == 'McClellan'
          and plan['second_in_command'] == 'McClellan')
    check('No origin-eligible companion was omitted or illegally carried',
          not [g for g in dc.generals if g != 'Pope' and pre.generals[g]['political'] <= 4])
    check('Departure leaves real Army5infantry/5generals and its guard',
          11 - 6 == 5 and len(dc.generals) - 1 == 5 <= (11 - 6) + 3 and 11 - 6 >= 2)
    check('Target is one leaderless infantry without Army cavalry fort or protected status',
          win.infantry['CSA'] == 1 and not win.generals and not win.army and not win.cavalry
          and not win.fort and not win.coastal_fort and not win.resource_value
          and 'Winchester, VA' not in pre.capitals.values()
          and not nodes['Winchester, VA']['properties']['union_state_capital'])

    expected_route = [('Washington, DC', 'Frederick', 'east:0089', 'road'),
                      ('Frederick', 'Harpers Ferry', 'east:0017', 'rail'),
                      ('Harpers Ferry', 'Winchester, VA', 'east:0091', 'road')]
    for i, ((a, b, eid, mode), step) in enumerate(zip(expected_route, plan['steps']), 1):
        edge = edges[eid]
        check(f'Route{i} is its actual reviewed dated ordinary nonriver connection',
              {a, b} == {edge['a'], edge['b']} and step['destination'] == b
              and step['edge_id'] == eid and step['mode'] == mode and mode in edge['modes']
              and edge['reviewed'] and edge['ordinary_strategy_movement']
              and edge['available_from_turn'] <= pre.turn and edge.get('river') is None
              and not any(edge['blue_bar_at_endpoints'].values()))
    check('Three ordered moves contain no pickup drop conversion or extra loop',
          len(plan['steps']) == 3 and all(s['action'] == 'move' and not any(s.get(k) for k in
          ('pickup_infantry', 'drop_infantry', 'pickup_cavalry', 'drop_cavalry', 'pickup_generals', 'drop_generals'))
          for s in plan['steps']))
    check('Mixed road rail route costs3 ordinary CorpsMP without bonus',
          plan['movement_allowance'] == fields['movement_allowance'] == 8 and not plan['rail_bonus']
          and fields['movement_spent'] == 3 and fields['steps_executed'] == [
              {'index': i, 'action': 'move', 'space': b, 'movement_spent': i + 1}
              for i, (_, b, _, _) in enumerate(expected_route)])

    def control(space):
        s = pre.spaces[space]
        return s.pc if s.pc is not None else s.home_side

    def ordinary_neighbors(name):
        for edge in edges.values():
            if name not in (edge['a'], edge['b']) or not set(edge['modes']) & {'road', 'rail'}:
                continue
            if not edge['ordinary_strategy_movement'] or edge['available_from_turn'] > pre.turn:
                continue
            yield edge['b'] if edge['a'] == name else edge['a'], edge

    for target in ('Frederick', 'Harpers Ferry', 'Winchester, VA'):
        occupied = pre.spaces[target].infantry['USA'] > 0 or pre.spaces[target].fort == 'USA'
        interceptors = [] if occupied else [n for n, e in ordinary_neighbors(target)
            if (pre.spaces[n].infantry['CSA'] or pre.spaces[n].cavalry)
            and any(pre.generals[g]['side'] == 'CSA' for g in pre.spaces[n].generals)]
        check('No actual ordinary interceptor can enter ' + target, not interceptors,
              'Frederick already has USA infantry' if occupied else 'No adjacent Confederate general force')

    windows = [e for e in entries if e['kind'] == 'response']
    check('All eight actual response windows run in source order',
          [e['window'] for e in windows] == ['activation'] + ['before_expenditure', 'entry'] * 3 + ['battle_start'])
    check('Every response window records an implemented source-backed service',
          all(e['details'].get('implemented') is True and e['details'].get('source_sections') for e in windows))
    decisions = [d for e in windows for d in e['details'].get('decisions', ())]
    check('Leaderless Division receives no actual discretionary retreat die',
          decisions == [{'action': 'retreat_before_battle', 'destination': 'Strasburg',
                         'success': False, 'automatic': False, 'die': None}])
    check('No response modifies the actual battle or intercepts the active Corps',
          all(not e['details'].get('battle_context', {}).get('intercepted')
              and not e['details'].get('battle_context', {}).get('responses') for e in windows))

    def land_loc_path(path, side, *, excluded=None):
        other = 'CSA' if side == 'USA' else 'USA'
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

    usa_loc = ['Harpers Ferry', 'Chambersburg', 'Harrisburg']
    csa_loc = ['Winchester, VA', 'Strasburg', 'Culpepper', 'Gordonsville', 'Hanover', 'Richmond']
    csa_pair = ['Richmond', 'Drewys Bluff', 'Suffolk', 'Weldon', 'Goldsboro', 'Fayetteville, NC']
    check('Independent actual attacker approach LOC reaches northern rail supply',
          control('Harpers Ferry') == 'USA' and land_loc_path(usa_loc, 'USA')
          and nodes['Harrisburg']['properties']['north_exit_rail'], usa_loc)
    check('Independent defender battle LOC never uses attacker origin HarpersFerry',
          land_loc_path(csa_loc, 'CSA', excluded='Harpers Ferry'), csa_loc)
    check('Confederate ultimate resource is paired with another actual undestroyed source',
          land_loc_path(csa_pair, 'CSA') and all(pre.spaces[n].resource_value > 0
          and not pre.spaces[n].resource_destroyed for n in ('Richmond', 'Fayetteville, NC')), csa_pair)
    check('Independent occupied endpoint LOC exists despite hostile WinchesterPC',
          control('Winchester, VA') == 'CSA'
          and land_loc_path(['Winchester, VA'] + usa_loc, 'USA'))
    check('Actual battle supply evidence uses proper source spaces and exclusion',
          battle['supply_evidence']['USA']['actual_query_space'] == 'Harpers Ferry'
          and battle['supply_evidence']['CSA']['actual_query_space'] == 'Winchester, VA'
          and battle['supply_evidence']['USA']['result']['status'] == 'supplied'
          and battle['supply_evidence']['CSA']['result']['status'] == 'supplied'
          and 'Harpers Ferry' in battle['supply_evidence']['CSA']['result']['evidence']['excluded_spaces'])
    check('Shenandoah attrition exception is not substituted for battle supply',
          all('valley' not in json.dumps(x).lower() for x in battle['supply_evidence'].values()))

    check('Six plus one is Medium and below10to1 overrun', 6 <= 6 + 1 <= 19 and 6 < 10 * 1)
    expected_parts = {'commander': 1, 'subordinates': 0, 'elite': 0, 'ratio': 4,
                      'fort': 0, 'interception': 0, 'opponent_out_of_supply': 0, 'event': 0}
    check('Actual attacker DRM equals Pope1 plus5to1-or-more ratio4 only',
          battle['drm']['USA']['parts'] == expected_parts and battle['drm']['USA']['total'] == 5)
    check('Actual defender has zero final DRM and no contributed general',
          all(v == 0 for v in battle['drm']['CSA']['parts'].values())
          and battle['drm']['CSA']['total'] == 0 and battle['drm']['CSA']['commander'] is None)
    check('Actual complete battle inputs match independent7SPlandCorps fixture',
          battle['inputs'] == {'attacker_sp': 6, 'defender_sp': 1, 'attacker_drm': 5,
              'defender_drm': 0, 'resource_or_capital': False, 'defender_fort': False,
              'defender_general': False, 'naval': False, 'attacker_force': 'corps',
              'land_fort_mutual_elimination_profile': 'fort_survives'})
    check('Literal rendered Medium columns match separate legacy transcription',
          MEDIUM_ATT == LEGACY_CRT['medium']['attacker_losses']
          and MEDIUM_DEF == LEGACY_CRT['medium']['defender_losses'])
    check('Actual dice5/6 produce modified10/6 and printed3star/1',
          (5 + 5, 6 + 0, MEDIUM_DEF[9], MEDIUM_ATT[5]) == (10, 6, 3, 1)
          and (outcome['attacker_die'], outcome['defender_die'], outcome['attacker_modified'],
               outcome['defender_modified'], outcome['raw_crt_against_defender'], outcome['raw_crt_against_attacker'])
              == (5, 6, 10, 6, 3, 1)
          and outcome['asterisk_printed'] and outcome['asterisk_effective'])
    check('Formal winner uses raw3versus1 rather than capped1versus1',
          3 > 1 and outcome['battle_winner'] == 'attacker' and battle['winner'] == 'USA')
    check('Actual casualties respect victim and twice-inflictor caps',
          min(6, MEDIUM_ATT[5], 2 * 1) == 1 and min(1, MEDIUM_DEF[9], 2 * 6) == 1
          and battle['casualties']['USA']['infantry_losses'] == 1
          and battle['casualties']['CSA']['infantry_losses'] == 1)
    check('Legacy actual pair independently matches survivors formal winner and occupation',
          resolve_roll(Battle(6, 1, 5, 0, attacker_force='corps'), 5, 6) == outcome)
    check('Surviving attacker occupies with5SP; no retreat or mutual rescue',
          outcome['attacker_sp_before_retreat'] == 5 and outcome['defender_sp_before_retreat'] == 0
          and outcome['occupation'] == 'attacker' and not outcome['mutual_elimination_rescue']
          and battle['retreats'] == {})
    check('Raw modified10 creates only a possible general window;7.72 exempts attacker',
          outcome['possible_general_casualty_window'] is True and 6 >= 3 * 1
          and not win.generals and battle['casualties']['USA']['general_casualty'] is None
          and battle['casualties']['CSA']['general_casualty'] is None)
    check('No general-casualty or retreat dice appear in actual roll ledger',
          battle['rolls'] == [{'purpose': 'battle', 'attacker_die': 5, 'defender_die': 6}])
    rng = random.Random(); rng.setstate(pre.dice_rng_state)
    dice = [rng.randint(1, 6), rng.randint(1, 6)]
    check('Real seeded RNG advances exactly two d6 calls, not a casualty call',
          dice == [5, 6] and rng.getstate() == after.dice_rng_state)
    check('Other randomness and Dispatch do not advance during action',
          pre.general_rng_state == after.general_rng_state
          and normalized(pre.dispatch_state) == normalized(after.dispatch_state)
          and pre.deck.rng_state == after.deck.rng_state)

    check('Rule continuation is available but recorded plan ends at its objective',
          6 >= 2 * 1 and battle['continue_allowed'] and outcome['may_continue_before_other_checks']
          and fields['endpoint'] == choice['objective'] == 'Winchester, VA'
          and fields['stopped'] is None and len(fields['steps_executed']) == 3)
    check('One real13 normal payment and no response/replacement card',
          after.hands['USA'] == [n for n in pre.hands['USA'] if n != 13]
          and after.hands['CSA'] == pre.hands['CSA']
          and after.deck.discard == pre.deck.discard + [13]
          and after.deck.draw_pile == pre.deck.draw_pile and after.deck.removed == pre.deck.removed
          and after.deck.resolving == pre.deck.resolving == []
          and after.deck.draws == pre.deck.draws)
    check('Exactly one normal round completes and next side is CSA',
          after.normal_round == {'USA': 3, 'CSA': 2} and after.strategy_round == pre.strategy_round + 1
          and after.current_side == 'CSA' and after.turn == pre.turn == 2 and after.phase == pre.phase == 'strategy')
    check('Objective retains one normal play for real later control; opponent objective is unchanged',
          after.objectives['USA'] == {'target': 'Winchester, VA', 'plays_remaining': 1}
          and after.objectives['CSA'] == pre.objectives['CSA'])
    check('Whole-board infantry totals lose exactly one each; cavalry is conserved',
          (pre.total_infantry('USA'), pre.total_infantry('CSA')) == (35, 27)
          and (after.total_infantry('USA'), after.total_infantry('CSA')) == (34, 26)
          and pre.cavalry == after.cavalry)
    check('WashingtonArmy5 and WinchesterPope5 have exact legal source/endpoint organization',
          after.spaces['Washington, DC'].infantry['USA'] == 5 and len(after.spaces['Washington, DC'].generals) == 5
          and after.spaces['Winchester, VA'].infantry == {'USA': 5, 'CSA': 0}
          and after.spaces['Winchester, VA'].generals == ['Pope']
          and after.generals['Pope']['space'] == 'Winchester, VA' and after.generals['Pope']['status'] == 'map')
    expected_army = deepcopy(source_army); expected_army['subordinates'].remove('Pope')
    check('SourceArmy commander/remaining roster/cavalry/elite exactly retained',
          after.armies == {'Army of the Potomac': expected_army})
    check('All other generals retain exact identities ratings and status',
          all(after.generals[g] == pre.generals[g] for g in pre.generals if g != 'Pope'))
    check('No PC fort resource capital state or immediate SW effect',
          all((s.pc, s.fort, s.resource_destroyed, s.resource_value, s.coastal_fort)
              == (after.spaces[n].pc, after.spaces[n].fort, after.spaces[n].resource_destroyed,
                  after.spaces[n].resource_value, after.spaces[n].coastal_fort) for n, s in pre.spaces.items())
          and pre.state_control == after.state_control and pre.capitals == after.capitals
          and pre.sw == after.sw == {'USA': {'value': 103, 'direction': '+'}, 'CSA': {'value': 103, 'direction': '+'}}
          and not fields['sw_transactions'] and not battle['sw_transactions'])
    check('No general or Army enters a death/return track and game is not ended',
          pre.army_return_track == after.army_return_track
          and pre.cavalry_sp_return_track == after.cavalry_sp_return_track
          and not after.game_over and after.result is None)

    expected = normalized(pre.to_dict())
    expected['spaces']['Washington, DC']['infantry']['USA'] -= 6
    expected['spaces']['Washington, DC']['generals'].remove('Pope')
    expected['spaces']['Winchester, VA']['infantry'] = {'USA': 5, 'CSA': 0}
    expected['spaces']['Winchester, VA']['generals'].append('Pope')
    expected['generals']['Pope']['space'] = 'Winchester, VA'
    expected['armies']['Army of the Potomac']['subordinates'].remove('Pope')
    expected['deck']['hands']['USA'].remove(13); expected['deck']['discard'].append(13)
    expected['current_side'] = 'CSA'; expected['normal_round']['USA'] += 1
    expected['strategy_round'] += 1
    expected['objectives']['USA'] = {'target': 'Winchester, VA', 'plays_remaining': 1}
    expected['dice_rng_state'] = normalized(rng.getstate())
    actual = normalized(after.to_dict())
    expected.pop('logs'); actual.pop('logs')
    check('Complete nonlog after-state equals independent exact manual delta', expected == actual)
    check('Prior logs are intact and action appends only its actual service/battle/normal ledger',
          after.logs[:len(pre.logs)] == pre.logs
          and Counter(x['kind'] for x in after.logs[len(pre.logs):]) == Counter(
              {'response_move_state': 9, 'response_battle_commit': 1, 'battle': 1, 'normal': 1}))
    logged_battles = [x for x in after.logs[len(pre.logs):] if x['kind'] == 'battle']
    check('Actual Medium battle log has correct precommit and owning-normal timing',
          len(logged_battles) == 1 and logged_battles[0]['size'] == 'medium'
          and logged_battles[0]['details'] == battle and logged_battles[0]['strategy_round'] == 4
          and logged_battles[0]['normal_round'] == {'USA': 2, 'CSA': 2}
          and logged_battles[0]['owning_normal_round'] == {'USA': 3, 'CSA': 2}
          and logged_battles[0]['armies'] == {'USA': None, 'CSA': None})

    relevant_sources = ['src/simulation/military.py', 'src/simulation/battle.py', 'src/combat.py',
        'src/simulation/services.py', 'src/simulation/response_policy.py', 'src/simulation/responses.py',
        'src/simulation/state.py', 'src/simulation/turns.py', 'src/simulation/controller.py',
        'src/simulation/supply.py', 'src/simulation/naval.py', 'src/simulation/graph.py',
        'scripts/run_operator_pilot.py', 'docs/DESIGN_SPECIFICATION.md', 'docs/FORCE_PROCEDURE.md',
        'data/simulation/map_east.json', 'data/module_cards.json', 'data/module_generals.json',
        'research/rules_2024.pdf', 'research/rules_module_2014.pdf']
    source_hashes = {p: digest(p) for p in relevant_sources}
    check('Actual record critical engine/input hashes still match current frozen source',
          all(row['source_hashes'].get(p) == source_hashes[p] for p in relevant_sources
              if p in row['source_hashes']))

    #The one permitted full isolated action replay occurs only after source,
    #table and accounting assertions above. It uses the same exact recorded
    #choice, not a new generator and not a new game/sample.
    replay = pre.clone(); REPLAYS += 1
    replay_receipt = apply_choice(replay, graph, deepcopy(choice), 'play')
    check('One isolated same-choice replay matches entire actual receipt', replay_receipt == row['receipt'])
    check('Isolated replay matches entire saved actual after-state',
          replay.canonical_hash() == row['after_state'] == after.canonical_hash()
          and normalized(replay.to_dict()) == normalized(after.to_dict()))
    check('Original immutable snapshots and frozen own input remain unchanged',
          all(digest(p) == h for p, h in frozen_hashes.items()))

    return {'source_hashes': source_hashes, 'input_hashes': frozen_hashes,
        'actual_before_state_hash': row['before_state'], 'actual_after_state_hash': row['after_state'],
        'actual_battle': {'size': 'medium', 'forces': {'USA': 6, 'CSA': 1},
            'drm': {'USA': 5, 'CSA': 0}, 'dice': [5, 6], 'modified': [10, 6],
            'raw_losses': {'USA': 1, 'CSA': 3}, 'actual_losses': {'USA': 1, 'CSA': 1},
            'survivors': {'USA': 5, 'CSA': 0}, 'winner': 'USA', 'occupation': 'USA',
            'general_casualty_dice': 0, 'response_windows': 8,
            'retreat_metadata': 'Ineligible leaderless Division evaluation; successfalse/dienull is not a rolled failure'},
        'independent_positive_loc_paths': {'USA_approach': usa_loc, 'CSA_defender': csa_loc,
                                         'CSA_paired_source': csa_pair},
        'legacy_medium_columns': {'Att': MEDIUM_ATT, 'Def': MEDIUM_DEF},
        'historical_normal_plays_after_record28': 13}


if __name__ == '__main__':
    result = {}; error = None
    try:
        result = main()
    except Exception as exc:
        error = {'type': type(exc).__name__, 'message': str(exc)}
    result.update(created_utc=datetime.now(timezone.utc).isoformat(), passed=error is None,
        checks_run=len(CHECKS), checks_passed=sum(x['passed'] for x in CHECKS),
        checks_failed=sum(not x['passed'] for x in CHECKS), checks=CHECKS,
        error=error, isolated_same_choice_replays=REPLAYS,
        checker_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        author_overlap={'military.py': 'Authored by this reviewer; movement/source audit is not independent of that author',
                        'battle.py': 'Authored by battle_engine, not this reviewer',
                        'combat.py': 'Legacy separate author; checked against literal primary CRT'},
        complete_games=0, new_historical_actions=0,
        limits=['One actual accepted Medium combat/accounting audit; no full game or strength evidence',
                'One same-choice replay is verification of the accepted action, not another sample',
                'No current or future opponent decision/view used',
                'No exhaustive automatic policy or all response/event branches certified'])
    (OUT / 'USA007_actual_review.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('passed', 'checks_run', 'checks_passed', 'checks_failed',
          'error', 'isolated_same_choice_replays', 'complete_games', 'new_historical_actions')}, indent=2))
    if error is not None:
        sys.exit(1)
