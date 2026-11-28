"""Live Division component witnesses; these positions are not played games."""
from copy import deepcopy
import json
from pathlib import Path
import random
import unittest

from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.turns import TurnDriver
from src.simulation.graph import MapGraph
from src.simulation.controller import initialize_dispatches
from src.simulation.services import RulesServices
from src.simulation.response_policy import ResponsePolicy
from src.simulation.battle import resolve_land_battle
from src.simulation.naval import NavalResolver
from src.simulation.military import MilitaryStep
from src.simulation.runner import attach_known_map_properties
from src.simulation.division_live import prepare_division_move, play_prepared_division_move

GRAPH = MapGraph.load()
DISPATCHES = json.loads((Path(__file__).resolve().parents[2] / 'data/dispatch_decks.json').read_text())['cards']


def position(side='USA', card=35, *, blank=False, opposing_cards=()):
    state = new_1861_state(1)
    attach_known_map_properties(state, GRAPH)
    if blank:
        for space in state.spaces.values():
            space.infantry = {'USA': 0, 'CSA': 0}
            space.generals = []; space.cavalry = []; space.army = None; space.fort = None
        state.armies = {}; state.cavalry = {}; state.available_forts = {'USA': 12, 'CSA': 6}
        for general in state.generals.values():
            general.update(status='future', space=None, revealed=False)
    for number in (card,) + tuple(opposing_cards):
        state.deck.draw_pile.remove(number)
    state.hands[side] = [card]
    state.hands['CSA' if side == 'USA' else 'USA'] = list(opposing_cards)
    state.phase = 'strategy'; state.current_side = side
    initialize_dispatches(state)
    state.validate()
    return state


def move(a, b, *, mode=None, bar=None):
    choices = [e for e in GRAPH.edges if {e['a'], e['b']} == {a, b}
               and (mode is None or mode in e['modes'])
               and set(e['modes']) & {'rail', 'road'}]
    if bar is not None:
        choices = [e for e in choices if e['blue_bar_at_endpoints'] == bar]
    edge = choices[0]
    return MilitaryStep('move', b, edge['source_record_id'],
                        mode or ('rail' if 'rail' in edge['modes'] else 'road'))


def route_steps(route):
    return tuple(move(a, b) for a, b in zip(route, route[1:]))


def general(state, name, space):
    state.generals[name].update(status='map', space=space, revealed=True)
    state.spaces[space].generals.append(name)


def seed_dice(state, values):
    for seed in range(10000):
        rng = random.Random(seed)
        before = rng.getstate()
        if [rng.randint(1, 6) for _ in values] == list(values):
            state.dice_rng_state = before
            return
    raise AssertionError('Declared controlled dice sequence not found')


def controlled_policy():
    # Battle fixtures declare supplied forces to isolate actual response/CRT
    # mechanics. The exact Cincinnati route below instead uses live supply.
    def loc(state, side, place, excluded_space=None):
        return {'status': 'supplied', 'path': (place,), 'source': 'Declared controlled-position battle LOC'}
    def dispatch(view, side):
        return next(d for d in DISPATCHES if d['id'] == side + '-01')
    policy = ResponsePolicy(GRAPH, loc, crossing=lambda s, who, a, b, e, f: NavalResolver(s, GRAPH).crossing_allowed(who, a, b, e, f),
                            naval_oracle=lambda s: NavalResolver(s, GRAPH), local_connectivity_complete=True,
                            dispatch_provider=dispatch)
    return policy, loc


class LiveDivisionTests(unittest.TestCase):
    def test_exact_cincinnati_charleston_branch_uses_real_responses_and_live_supply(self):
        state = position()
        services = RulesServices(state, GRAPH, local_connectivity_complete=True)
        response = services.enable_responses()
        route = ('Cincinnati', 'Washington, OH', 'Jackson, OH', 'Parkersburg', 'Charleston, WV')
        before_total = state.total_infantry('USA')
        before_pc = {n: s.pc for n, s in state.spaces.items()}
        before_generals = deepcopy(state.generals)
        before_sw = deepcopy(state.sw); before_dice = state.dice_rng_state
        self.assertEqual('supplied', services.supply(state, 'USA', route[0]).status)
        plan = prepare_division_move(state, GRAPH, 'USA', 35, route[0], 1, route_steps(route))
        self.assertEqual(5, plan.movement_allowance)
        receipt = play_prepared_division_move(TurnDriver(state), GRAPH, plan, services.supply,
                    crossing=services.crossing, response=response, battle=services.battle)
        self.assertEqual('Charleston, WV', receipt.details['endpoint'])
        self.assertEqual(4, receipt.details['movement_spent'])
        self.assertEqual([0, 0, 0, 0, 1], [state.spaces[n].infantry['USA'] for n in route])
        self.assertEqual(before_total, state.total_infantry('USA'))
        self.assertEqual(before_pc, {n: s.pc for n, s in state.spaces.items()})
        self.assertEqual(before_generals, state.generals); self.assertEqual(before_sw, state.sw)
        self.assertEqual(before_dice, state.dice_rng_state)
        self.assertEqual({'USA': 1, 'CSA': 0}, state.normal_round)
        self.assertEqual([35], state.deck.discard)
        self.assertEqual('supplied', services.supply(state, 'USA', route[-1]).status)
        windows = [e['window'] for e in receipt.details['entries'] if e['kind'] == 'response']
        self.assertEqual(['activation'] + ['before_expenditure', 'entry'] * 4, windows)

    def test_actual_haversacks_cancels_csa_division_without_extra_normal_round(self):
        state = position('CSA', blank=True, opposing_cards=(1,))
        state.spaces['Winchester, VA'].infantry['CSA'] = 1
        state.objectives['USA'] = {'target': 'Manassas', 'plays_remaining': 2}
        policy, loc = controlled_policy(); before_dice = state.dice_rng_state
        plan = prepare_division_move(state, GRAPH, 'CSA', 35, 'Winchester, VA', 1,
                                     route_steps(('Winchester, VA', 'Strasburg', 'Manassas')))
        receipt = play_prepared_division_move(TurnDriver(state), GRAPH, plan, loc,
                    response=policy, battle=resolve_land_battle)
        self.assertEqual('response_cancelled', receipt.details['stopped'])
        self.assertEqual('Winchester, VA', receipt.details['endpoint'])
        self.assertEqual(1, state.spaces['Winchester, VA'].infantry['CSA'])
        self.assertEqual({1, 35}, set(state.deck.discard))
        self.assertEqual({'USA': 0, 'CSA': 1}, state.normal_round)
        self.assertEqual(before_dice, state.dice_rng_state)

    def test_actual_mud_stops_before_second_mp_and_pays_real_interrupt(self):
        state = position('CSA', blank=True, opposing_cards=(7,))
        state.spaces['Winchester, VA'].infantry['CSA'] = 1
        state.objectives['USA'] = {'target': 'Staunton', 'plays_remaining': 2}
        policy, loc = controlled_policy(); before_dice = state.dice_rng_state
        plan = prepare_division_move(state, GRAPH, 'CSA', 35, 'Winchester, VA', 1,
                    route_steps(('Winchester, VA', 'Strasburg', 'Staunton')))
        receipt = play_prepared_division_move(TurnDriver(state), GRAPH, plan, loc, response=policy)
        self.assertEqual('Strasburg', receipt.details['endpoint'])
        self.assertEqual(1, receipt.details['movement_spent'])
        self.assertEqual(1, receipt.details['movement_allowance'])
        self.assertEqual('response_movement_limit', receipt.details['stopped'])
        self.assertEqual({7, 35}, set(state.deck.discard))
        self.assertEqual({'USA': 0, 'CSA': 1}, state.normal_round)
        self.assertEqual(before_dice, state.dice_rng_state)

    def test_real_interception_moves_defender_rolls_and_resolves_division_battle(self):
        state = position(blank=True)
        state.spaces['Cincinnati'].infantry['USA'] = 1
        state.spaces['Zanesville'].infantry['CSA'] = 4
        state.spaces['Zanesville'].pc = 'CSA'
        general(state, 'Longstreet', 'Zanesville')
        policy, loc = controlled_policy(); seed_dice(state, (1, 1, 1))
        before_total = state.total_infantry('USA') + state.total_infantry('CSA')
        plan = prepare_division_move(state, GRAPH, 'USA', 35, 'Cincinnati', 1,
                                     (move('Cincinnati', 'Washington, OH'),))
        receipt = play_prepared_division_move(TurnDriver(state), GRAPH, plan, loc,
                    response=policy, battle=resolve_land_battle)
        reactions = [e['details'] for e in receipt.details['entries'] if e['kind'] == 'response' and e['window'] == 'entry']
        self.assertTrue(reactions[0]['battle_context']['intercepted'])
        self.assertEqual(0, state.spaces['Zanesville'].infantry['CSA'])
        self.assertEqual('Washington, OH', state.generals['Longstreet']['space'])
        battle = next(e for e in receipt.details['entries'] if e['kind'] == 'battle')['details']
        self.assertEqual(2, battle['drm']['CSA']['parts']['interception'])
        self.assertEqual('DIVISION', receipt.details['plan']['kind'])
        self.assertIn(receipt.details['stopped'], {'battle_stop', 'formation_eliminated'})
        self.assertLess(state.total_infantry('USA') + state.total_infantry('CSA'), before_total)
        self.assertEqual({'USA': 1, 'CSA': 0}, state.normal_round)

    def test_division_stops_after_actual_won_battle_and_never_converts_pc(self):
        state = position(card=12, blank=True)
        state.spaces['Cincinnati'].infantry['USA'] = 3
        state.spaces['Washington, OH'].infantry['CSA'] = 1
        state.spaces['Washington, OH'].pc = 'CSA'
        policy, loc = controlled_policy(); seed_dice(state, (6, 1))
        plan = prepare_division_move(state, GRAPH, 'USA', 12, 'Cincinnati', 3,
                    route_steps(('Cincinnati', 'Washington, OH', 'Jackson, OH')))
        receipt = play_prepared_division_move(TurnDriver(state), GRAPH, plan, loc,
                    response=policy, battle=resolve_land_battle)
        self.assertEqual('Washington, OH', receipt.details['endpoint'])
        self.assertEqual(1, receipt.details['movement_spent'])
        self.assertEqual('battle_stop', receipt.details['stopped'])
        self.assertEqual('CSA', state.spaces['Washington, OH'].pc)
        self.assertEqual(0, state.spaces['Jackson, OH'].infantry['USA'])

    def test_drops_use_only_initial_payload_and_do_not_pick_up_stationary_sp(self):
        state = position(card=12, blank=True)
        state.spaces['Cincinnati'].infantry['USA'] = 3
        state.spaces['Falmouth'].infantry['USA'] = 1
        policy, loc = controlled_policy(); total = state.total_infantry('USA')
        steps = (move('Cincinnati', 'Falmouth'), MilitaryStep('transfer', drop_infantry=2),
                 move('Falmouth', 'Lexington, KY'))
        plan = prepare_division_move(state, GRAPH, 'USA', 12, 'Cincinnati', 3, steps)
        receipt = play_prepared_division_move(TurnDriver(state), GRAPH, plan, loc, response=policy)
        self.assertEqual(3, state.spaces['Falmouth'].infantry['USA'])
        self.assertEqual(1, state.spaces['Lexington, KY'].infantry['USA'])
        self.assertEqual(1, receipt.details['formation']['infantry'])
        self.assertEqual(total, state.total_infantry('USA'))
        for bad in (MilitaryStep('transfer', pickup_infantry=1), MilitaryStep('convert'),
                    MilitaryStep('transfer', pickup_generals=('Burnside',))):
            other = position(card=12, blank=True); other.spaces['Cincinnati'].infantry['USA'] = 3
            with self.assertRaises(ValueError):
                prepare_division_move(other, GRAPH, 'USA', 12, 'Cincinnati', 3, (bad, move('Cincinnati', 'Falmouth')))

    def test_5_42_enemy_pc_needs_friendly_state_but_neutral_border_entry_is_legal(self):
        state = position(blank=True); state.spaces['Cincinnati'].infantry['USA'] = 1
        state.spaces['Falmouth'].pc = 'CSA'
        with self.assertRaises(ValueError):
            prepare_division_move(state, GRAPH, 'USA', 35, 'Cincinnati', 1, (move('Cincinnati', 'Falmouth'),))
        state.spaces['Falmouth'].pc = None
        prepare_division_move(state, GRAPH, 'USA', 35, 'Cincinnati', 1, (move('Cincinnati', 'Falmouth'),))
        state.spaces['Washington, OH'].pc = 'CSA'
        prepare_division_move(state, GRAPH, 'USA', 35, 'Cincinnati', 1, (move('Cincinnati', 'Washington, OH'),))

    def test_actual_last_sp_army_detachment_pays_sw_and_returns_real_generals(self):
        state = position(card=18, blank=True)
        state.spaces['Washington, DC'].infantry['USA'] = 2
        state.spaces['Washington, DC'].army = 'Army of the Potomac'
        general(state, 'McDowell', 'Washington, DC')
        state.armies['Army of the Potomac'] = {'side': 'USA', 'space': 'Washington, DC',
            'commander': 'McDowell', 'subordinates': [], 'cavalry': [], 'elite': 0}
        policy, loc = controlled_policy(); total = state.total_infantry('USA')
        plan = prepare_division_move(state, GRAPH, 'USA', 18, 'Washington, DC', 2,
                                     (move('Washington, DC', 'Frederick'),))
        receipt = play_prepared_division_move(TurnDriver(state), GRAPH, plan, loc, response=policy)
        self.assertNotIn('Army of the Potomac', state.armies)
        self.assertEqual('Army of the Potomac', state.army_return_track[0]['name'])
        self.assertEqual('returning', state.generals['McDowell']['status'])
        self.assertEqual(state.turn + 1, state.generals['McDowell']['return_turn'])
        self.assertTrue(any(t['side'] == 'USA' and t['base'] == -10 for t in receipt.details['sw_transactions']))
        self.assertEqual(2, state.spaces['Frederick'].infantry['USA'])
        self.assertEqual(total, state.total_infantry('USA'))

    def test_missing_services_and_failed_late_battle_rollback_card_responses_and_rng(self):
        state = position(blank=True, opposing_cards=(28,))
        state.spaces['Cincinnati'].infantry['USA'] = 1
        state.spaces['Washington, OH'].infantry['CSA'] = 1
        policy, loc = controlled_policy()
        plan = prepare_division_move(state, GRAPH, 'USA', 35, 'Cincinnati', 1,
                                     (move('Cincinnati', 'Washington, OH'),))
        before = state.canonical_hash()
        with self.assertRaises(RulesBlocked):
            play_prepared_division_move(TurnDriver(state), GRAPH, plan, loc)
        self.assertEqual(before, state.canonical_hash())
        def missing_battle(work, force, a, b, context):
            self.assertNotIn(28, work.hands['CSA'])
            raise RulesBlocked('Declared missing late consequence', subsystem='test_late_battle')
        with self.assertRaises(RulesBlocked):
            play_prepared_division_move(TurnDriver(state), GRAPH, plan, loc,
                response=policy, battle=missing_battle)
        self.assertEqual(before, state.canonical_hash())

    def test_five_or_seven_whole_friendly_rail_and_actual_oc_payload(self):
        state = position(blank=True); state.spaces['Cincinnati'].infantry['USA'] = 1
        def chain(path):
            if len(path) == 9:
                return path
            for other, edge in GRAPH.structural_neighbors(path[-1], mode='rail', turn=1):
                if other not in path and state.spaces[other].state in {'Ohio', 'Indiana', 'Illinois'}:
                    found = chain(path + [other])
                    if found:
                        return found
        route = chain(['Cincinnati']); self.assertIsNotNone(route)
        seven = tuple(move(a, b, mode='rail') for a, b in zip(route[:8], route[1:8]))
        plan = prepare_division_move(state, GRAPH, 'USA', 35, 'Cincinnati', 1, seven)
        self.assertEqual(7, plan.movement_allowance)
        self.assertTrue(plan.rail_bonus)
        with self.assertRaises(ValueError):
            prepare_division_move(state, GRAPH, 'USA', 35, 'Cincinnati', 1,
                tuple(move(a, b, mode='rail') for a, b in zip(route, route[1:])))
        state.spaces[route[3]].pc = 'CSA'
        with self.assertRaises(ValueError):
            prepare_division_move(state, GRAPH, 'USA', 35, 'Cincinnati', 1, seven)
        state.spaces['Cincinnati'].infantry['USA'] = 2
        with self.assertRaises(ValueError):
            prepare_division_move(state, GRAPH, 'USA', 35, 'Cincinnati', 2,
                                  (move('Cincinnati', 'Falmouth'),))

    def test_dover_crossing_uses_actual_tennessee_bar_not_cumberland_port_control(self):
        state = position('CSA', blank=True); state.spaces['McKenzie'].infantry['CSA'] = 1
        state.spaces['Paducah'].pc = 'CSA'; state.spaces['Paducah'].fort = 'CSA'
        state.available_forts['CSA'] -= 1
        naval = NavalResolver(state, GRAPH)
        self.assertIs(naval.naval_control('Dover, TN'), True)
        self.assertIs(naval.crossed_bar_control('Dover, TN'), False)
        policy, loc = controlled_policy()
        plan = prepare_division_move(state, GRAPH, 'CSA', 35, 'McKenzie', 1,
                                     (move('McKenzie', 'Dover, TN'),))
        receipt = play_prepared_division_move(TurnDriver(state), GRAPH, plan, loc,
                    crossing=lambda s, who, a, b, e, f: NavalResolver(s, GRAPH).crossing_allowed(who, a, b, e, f),
                    response=policy)
        self.assertEqual('Dover, TN', receipt.details['endpoint'])
        self.assertTrue(all(c['allowed'] for c in receipt.details['crossing_checks']))
        self.assertEqual(1, state.spaces['Dover, TN'].infantry['CSA'])

    def test_empty_fort_continues_without_battle_garrisoned_fort_uses_real_crt_and_stops(self):
        for defenders in (0, 1):
            with self.subTest(defenders=defenders):
                state = position(card=12, blank=True)
                state.spaces['Cincinnati'].infantry['USA'] = 3
                state.spaces['Washington, OH'].infantry['CSA'] = defenders
                state.spaces['Washington, OH'].pc = 'CSA'; state.spaces['Washington, OH'].fort = 'CSA'
                state.available_forts['CSA'] -= 1
                policy, loc = controlled_policy(); seed_dice(state, (6, 1))
                plan = prepare_division_move(state, GRAPH, 'USA', 12, 'Cincinnati', 3,
                            route_steps(('Cincinnati', 'Washington, OH', 'Jackson, OH')))
                receipt = play_prepared_division_move(TurnDriver(state), GRAPH, plan, loc,
                            response=policy, battle=resolve_land_battle)
                self.assertIsNone(state.spaces['Washington, OH'].fort)
                self.assertEqual('CSA', state.spaces['Washington, OH'].pc)
                self.assertEqual(1, len(state.fort_return_track))
                self.assertTrue(any(t['side'] == 'CSA' and t['base'] == -1 for t in receipt.details['sw_transactions']))
                self.assertEqual('Washington, OH' if defenders else 'Jackson, OH', receipt.details['endpoint'])
                battles = [e for e in receipt.details['entries'] if e['kind'] == 'battle']
                self.assertEqual(bool(defenders), bool(battles))

    def test_stationary_general_needs_real_support_or_fort(self):
        state = position(blank=True); state.spaces['Cincinnati'].infantry['USA'] = 1
        general(state, 'Burnside', 'Cincinnati')
        with self.assertRaises(RulesBlocked) as caught:
            prepare_division_move(state, GRAPH, 'USA', 35, 'Cincinnati', 1,
                                  (move('Cincinnati', 'Washington, OH'),))
        self.assertEqual('division_organizational_repair', caught.exception.subsystem)
        state.spaces['Cincinnati'].fort = 'USA'; state.available_forts['USA'] -= 1
        policy, loc = controlled_policy()
        plan = prepare_division_move(state, GRAPH, 'USA', 35, 'Cincinnati', 1,
                                     (move('Cincinnati', 'Washington, OH'),))
        play_prepared_division_move(TurnDriver(state), GRAPH, plan, loc, response=policy)
        self.assertEqual('Cincinnati', state.generals['Burnside']['space'])
        self.assertEqual(0, state.spaces['Cincinnati'].infantry['USA'])

    def test_actual_date_gate_and_campaign_missing_scope_are_explicit(self):
        state = position(blank=True); state.spaces['Danville'].infantry['USA'] = 1
        state.spaces['Danville'].pc = state.spaces['Greensboro'].pc = 'USA'
        with self.assertRaises(ValueError):
            prepare_division_move(state, GRAPH, 'USA', 35, 'Danville', 1,
                                  (move('Danville', 'Greensboro', mode='rail'),))
        prepare_division_move(state, GRAPH, 'USA', 35, 'Danville', 1,
                              (move('Danville', 'Greensboro', mode='road'),))
        state.turn = 10
        prepare_division_move(state, GRAPH, 'USA', 35, 'Danville', 1,
                              (move('Danville', 'Greensboro', mode='rail'),))
        with self.assertRaises(RulesBlocked) as caught:
            prepare_division_move(state, GRAPH, 'USA', 35, 'Danville', 1,
                                  (move('Danville', 'Greensboro', mode='rail'),), use='EC')
        self.assertEqual('division_campaign', caught.exception.subsystem)


if __name__ == '__main__':
    unittest.main(verbosity=2)
