"""Actual reserved-Campaign Division effects, resources and atomic boundaries.

Constructed source-rule fixtures and one initial-board Major Campaign, not
complete games or strength tests. No author/independent review test imported.
"""
from copy import deepcopy
import json
import random
import unittest

from src.simulation.campaign import (
    CampaignActivation, CampaignActivationResult, CampaignLedger, play_campaign,
)
from src.simulation.controller import initialize_dispatches, prepare_normal_dispatch
from src.simulation.division_live import (
    prepare_division_move, play_prepared_division_move,
    prepare_campaign_division_move, execute_prepared_division_activation,
)
from src.simulation.graph import MapGraph
from src.simulation.military import MilitaryStep
from src.simulation.runner import attach_known_map_properties
from src.simulation.services import RulesServices
from src.simulation.state import RulesBlocked, new_1861_state
from src.simulation.turns import TurnDriver


GRAPH = MapGraph.load()


def position(side='USA', card=84, *, blank=True, reserve=True, opposing_cards=()):
    state = new_1861_state(713)
    attach_known_map_properties(state, GRAPH)
    if blank:
        for space in state.spaces.values():
            space.infantry = {'USA': 0, 'CSA': 0}
            space.generals = []; space.army = None; space.cavalry = []
        state.armies = {}; state.cavalry = {}
        for general in state.generals.values():
            general.update(status='future', space=None, revealed=False)
    state.deck.draw_pile.remove(card); state.hands[side].append(card)
    opponent = 'CSA' if side == 'USA' else 'USA'
    for number in opposing_cards:
        state.deck.draw_pile.remove(number); state.hands[opponent].append(number)
    state.phase = 'strategy'; state.current_side = side
    initialize_dispatches(state); prepare_normal_dispatch(state)
    if reserve:
        state.deck.reserve(side, card, 'EC', kind='normal')
    state.validate()
    return state


def move(origin, destination, mode=None):
    edges = [e for e in GRAPH.edges if {e['a'], e['b']} == {origin, destination}
             and (mode in e['modes'] if mode else bool({'road', 'rail'} & set(e['modes'])))]
    edge = sorted(edges, key=lambda e: e['source_record_id'])[0]
    return MilitaryStep('move', destination, edge['source_record_id'],
                         mode or ('rail' if 'rail' in edge['modes'] else 'road'))


def route(*spaces):
    return tuple(move(a, b) for a, b in zip(spaces, spaces[1:]))


def general(state, name, space):
    state.generals[name].update(status='map', space=space, revealed=True)
    state.spaces[space].generals.append(name)


def army(state, space, infantry, commander='McDowell'):
    name = 'Army of the Potomac'
    state.spaces[space].infantry['USA'] = infantry
    state.spaces[space].army = name
    if commander:
        general(state, commander, space)
    state.armies[name] = {'side': 'USA', 'space': space, 'commander': commander,
                          'subordinates': [], 'cavalry': [], 'elite': 0}


def execute(state, plan, *, response=None, battle=None, context=None):
    services = RulesServices(state, GRAPH, local_connectivity_complete=True)
    bridge = services.enable_responses()
    return execute_prepared_division_activation(state, GRAPH, plan, services.supply,
        crossing=services.crossing, response=response or bridge,
        battle=battle or services.battle, context=context)


class CampaignDivisionTests(unittest.TestCase):
    def test_actual_two_sp_harpers_ferry_to_washington_restores_army_nine_to_eleven(self):
        state = position(); army(state, 'Washington, DC', 9)
        state.spaces['Harpers Ferry'].infantry['USA'] = 2
        before_pc = {n: t.pc for n, t in state.spaces.items()}
        before_generals = deepcopy(state.generals); before_dispatch = json.dumps(state.dispatch_state, sort_keys=True)
        before_rng = state.dice_rng_state; before_clocks = deepcopy(state.normal_round)
        before_resolving = deepcopy(state.deck.resolving)
        plan = prepare_campaign_division_move(state, GRAPH, 'USA', 84, 'Harpers Ferry', 2,
                         route('Harpers Ferry', 'Frederick', 'Washington, DC'))
        self.assertEqual(plan.activation_use, 'EC'); self.assertEqual(plan.pre_state_hash, plan.reserved_state_hash)
        receipt = execute(state, plan)
        self.assertEqual(receipt.details['movement_spent'], 2)
        self.assertEqual(receipt.details['endpoint'], 'Washington, DC')
        self.assertEqual(state.spaces['Harpers Ferry'].infantry['USA'], 0)
        self.assertEqual(state.spaces['Washington, DC'].infantry['USA'], 11)
        self.assertEqual(state.total_infantry('USA'), 11)
        self.assertEqual(before_pc, {n: t.pc for n, t in state.spaces.items()})
        self.assertEqual(before_generals, state.generals); self.assertEqual(before_rng, state.dice_rng_state)
        self.assertEqual(before_dispatch, json.dumps(state.dispatch_state, sort_keys=True)); self.assertEqual(before_clocks, state.normal_round)
        self.assertEqual(before_resolving, state.deck.resolving)
        self.assertEqual(state.deck.discard, []); self.assertEqual(state.hands['USA'], [])
        self.assertTrue(all(x['details']['implemented'] for x in receipt.details['entries']
                            if x['kind'] == 'response'))

    def test_campaign_authority_requires_its_actual_normal_resolving_ec(self):
        for change in ('held', 'not_campaign', 'oc', 'response_kind', 'wrong_side', 'phase', 'ended'):
            with self.subTest(change=change):
                state = position(reserve=False, card=64 if change == 'not_campaign' else 84)
                state.spaces['Cincinnati'].infantry['USA'] = 1
                number = 64 if change == 'not_campaign' else 84
                if change != 'held':
                    state.deck.reserve('USA', number, 'OC' if change == 'oc' else 'EC',
                                       kind='response' if change == 'response_kind' else 'normal')
                if change == 'wrong_side': state.current_side = 'CSA'
                if change == 'phase': state.phase = 'reinforcement'
                if change == 'ended': state.game_over = True; state.result = {'winner': 'USA'}
                before = state.to_dict()
                with self.assertRaises(ValueError):
                    prepare_campaign_division_move(state, GRAPH, 'USA', number, 'Cincinnati', 1,
                                                    route('Cincinnati', 'Washington, OH'))
                self.assertEqual(before, state.to_dict())

    def test_campaign_does_not_remove_actual_one_to_three_sp_capacity(self):
        state = position(); state.spaces['Cincinnati'].infantry['USA'] = 4
        for count in (0, 4, True):
            with self.subTest(count=count), self.assertRaises(ValueError):
                prepare_campaign_division_move(state, GRAPH, 'USA', 84, 'Cincinnati', count,
                                                route('Cincinnati', 'Washington, OH'))

    def test_separate_normal_and_campaign_executors_prevent_second_payment(self):
        state = position(); state.spaces['Cincinnati'].infantry['USA'] = 1
        campaign = prepare_campaign_division_move(state, GRAPH, 'USA', 84, 'Cincinnati', 1,
                                                  route('Cincinnati', 'Washington, OH'))
        before = state.to_dict()
        with self.assertRaises(ValueError): play_prepared_division_move(TurnDriver(state), GRAPH, campaign)
        self.assertEqual(before, state.to_dict())
        other = position(card=64, reserve=False); other.spaces['Cincinnati'].infantry['USA'] = 1
        normal = prepare_division_move(other, GRAPH, 'USA', 64, 'Cincinnati', 1,
                                       route('Cincinnati', 'Washington, OH'))
        before = other.to_dict()
        with self.assertRaises(ValueError): execute_prepared_division_activation(other, GRAPH, normal)
        self.assertEqual(before, other.to_dict())

    def test_initial_board_major_campaign_pays_once_for_three_distinct_real_divisions(self):
        state = position(blank=False, reserve=False)
        services = RulesServices(state, GRAPH, local_connectivity_complete=True)
        bridge = services.enable_responses()
        choices = [('Cincinnati', 1, route('Cincinnati', 'Washington, OH')),
                   ('Cairo', 1, route('Cairo', 'Jonesborough')),
                   ('Harpers Ferry', 2, route('Harpers Ferry', 'Frederick', 'Washington, DC'))]
        plans = {}; before_dispatch = json.dumps(state.dispatch_state, sort_keys=True)
        before_pc = {n: t.pc for n, t in state.spaces.items()}; before_generals = deepcopy(state.generals)
        def choose(view, ledger):
            index = ledger['slots_used']; origin, infantry, steps = choices[index]
            #The selector sees only own/public state; actual rule preparation
            #occurs in the executor after the outer ledger reserves components.
            tokens = tuple(sorted(t for t, where in ledger['infantry_positions'].items()
                           if where == origin and t not in ledger['used_components'])[:infantry])
            return CampaignActivation('division-' + str(index),
                {'kind': 'DIVISION', 'side': 'USA', 'origin': origin, 'infantry': infantry,
                 'generals': (), 'cavalry': (), 'army': None, 'commander': None, 'elite': 0},
                tokens, payload={'steps': steps})
        def effect(work, activation, reaction, ledger):
            f = activation.formation
            plan = prepare_campaign_division_move(work, GRAPH, 'USA', 84, f['origin'],
                                                  f['infantry'], activation.payload['steps'])
            receipt = execute_prepared_division_activation(work, GRAPH, plan, services.supply,
                crossing=services.crossing, response=bridge, battle=services.battle,
                context={'reaction_state': reaction})
            plans[activation.id] = receipt
            return CampaignActivationResult(receipt, infantry_updates=tuple(
                (token, receipt.details['endpoint']) for token in activation.infantry_tokens))
        receipt = play_campaign(TurnDriver(state), 'USA', 84, choose, effect)
        self.assertEqual(state.deck.discard, [84]); self.assertEqual(state.deck.resolving, [])
        self.assertEqual(state.normal_round, {'USA': 1, 'CSA': 0})
        self.assertEqual((state.total_infantry('USA'), state.total_infantry('CSA')), (19, 13))
        self.assertEqual(state.spaces['Washington, DC'].infantry['USA'], 7)
        self.assertEqual(before_dispatch, json.dumps(state.dispatch_state, sort_keys=True))
        self.assertEqual(before_pc, {n: t.pc for n, t in state.spaces.items()})
        self.assertEqual(before_generals, state.generals)
        self.assertEqual(receipt.details['campaign_ledger']['slots_used'], 3)
        self.assertEqual(len(plans), 3)
        self.assertEqual({r.details['plan']['activation_use'] for r in plans.values()}, {'EC'})

    def test_outer_component_ledger_rejects_same_sp_again_and_rolls_back_whole_card(self):
        state = position(reserve=False); state.spaces['Cincinnati'].infantry['USA'] = 1
        before = state.to_dict()
        def choose(view, ledger):
            origin, destination = ('Cincinnati', 'Washington, OH') if ledger['slots_used'] == 0 else ('Washington, OH', 'Jackson, OH')
            #Deliberately adversarial identity reuse; not the policy selector.
            token = 'infantry:Cincinnati:1'
            return CampaignActivation('bad-' + str(ledger['slots_used']),
                {'kind': 'DIVISION', 'side': 'USA', 'origin': origin, 'infantry': 1,
                 'generals': (), 'cavalry': (), 'army': None}, (token,), payload={'to': destination})
        def effect(work, activation, reaction, ledger):
            plan = prepare_campaign_division_move(work, GRAPH, 'USA', 84, activation.formation['origin'],
                    1, route(activation.formation['origin'], activation.payload['to']))
            receipt = execute(work, plan, context={'reaction_state': reaction})
            return CampaignActivationResult(receipt, infantry_updates=((activation.infantry_tokens[0], receipt.details['endpoint']),))
        with self.assertRaises(ValueError): play_campaign(TurnDriver(state), 'USA', 84, choose, effect)
        self.assertEqual(before, state.to_dict())

    def test_actual_interrupt_cancels_one_activation_but_keeps_outer_card_and_used_components(self):
        state = position('CSA', opposing_cards=(1,)); state.spaces['Richmond'].infantry['CSA'] = 1
        army(state, 'Hanover', 1, commander=None); state.spaces['Urbanna'].pc = 'USA'
        plan = prepare_campaign_division_move(state, GRAPH, 'CSA', 84, 'Richmond', 1,
                                              route('Richmond', 'Hanover'))
        ledger = CampaignLedger(state, 'CSA', 84)
        activation = CampaignActivation('cancelled-division',
            {**plan.formation(), 'origin': plan.origin}, ledger.available_infantry(plan.origin))
        reaction = ledger.reserve_activation(state, activation)
        before_dice = state.dice_rng_state
        receipt = execute(state, plan, context={'reaction_state': reaction})
        self.assertEqual(receipt.details['stopped'], 'response_cancelled')
        ledger.finish_activation(state, activation, CampaignActivationResult(receipt, cancelled=True))
        self.assertEqual(ledger.slots_used, 1); self.assertEqual(ledger.available_infantry('Richmond'), ())
        self.assertEqual(state.spaces['Richmond'].infantry['CSA'], 1)
        self.assertEqual(state.deck.discard, [1]); self.assertEqual(state.deck.resolving[0]['card'], 84)
        self.assertEqual(state.normal_round, {'USA': 0, 'CSA': 0}); self.assertEqual(before_dice, state.dice_rng_state)
        again = CampaignActivation('illegal-reactivation', activation.formation, activation.infantry_tokens)
        with self.assertRaises(ValueError): ledger.reserve_activation(state, again)

    def test_campaign_drops_preserve_actual_indices_counts_and_no_pickup(self):
        state = position(); state.spaces['Cincinnati'].infantry['USA'] = 3
        state.spaces['Falmouth'].infantry['USA'] = 1
        steps = (move('Cincinnati', 'Falmouth'), MilitaryStep('transfer', drop_infantry=2),
                 move('Falmouth', 'Lexington, KY'))
        plan = prepare_campaign_division_move(state, GRAPH, 'USA', 84, 'Cincinnati', 3, steps)
        receipt = execute(state, plan)
        self.assertEqual(state.spaces['Falmouth'].infantry['USA'], 3)
        self.assertEqual(state.spaces['Lexington, KY'].infantry['USA'], 1)
        self.assertEqual(receipt.details['steps_executed'][1],
            {'index': 1, 'action': 'drop', 'space': 'Falmouth', 'infantry_dropped': 2,
             'infantry_moving': 1, 'movement_spent': 1})
        self.assertEqual(receipt.details['formation']['infantry'], 1)
        self.assertEqual(state.total_infantry('USA'), 4)

    def test_campaign_unknown_after_actual_interception_roll_is_atomic(self):
        state = position(); state.spaces['Frederick'].infantry['USA'] = 1
        general(state, 'J. Johnston', 'Winchester, VA'); state.spaces['Winchester, VA'].infantry['CSA'] = 4
        state.dice_rng_state = random.Random(2).getstate()
        plan = prepare_campaign_division_move(state, GRAPH, 'USA', 84, 'Frederick', 1,
                                              route('Frederick', 'Harpers Ferry'))
        services = RulesServices(state, GRAPH, local_connectivity_complete=True); bridge = services.enable_responses()
        observed = []
        def unknown(work, force, origin, target, edge, context):
            old = work.dice_rng_state; result = bridge(work, force, origin, target, edge, context)
            if result.get('battle_context', {}).get('intercepted'):
                observed.append(old != work.dice_rng_state)
                raise RulesBlocked('Actual post-interception unknown fixture', subsystem='test_campaign_aftermath')
            return result
        before = state.to_dict()
        with self.assertRaises(RulesBlocked): execute(state, plan, response=unknown)
        self.assertEqual(observed, [True]); self.assertEqual(before, state.to_dict())

    def test_campaign_last_army_sp_detachment_uses_real_elimination_and_sw(self):
        state = position(); army(state, 'Washington, DC', 1)
        plan = prepare_campaign_division_move(state, GRAPH, 'USA', 84, 'Washington, DC', 1,
                                              route('Washington, DC', 'Frederick'))
        receipt = execute(state, plan)
        self.assertNotIn('Army of the Potomac', state.armies)
        self.assertEqual(state.sw['USA'], {'value': 90, 'direction': '-'})
        self.assertEqual(state.generals['McDowell']['status'], 'returning')
        self.assertEqual(state.army_return_track[0]['name'], 'Army of the Potomac')
        self.assertEqual(state.spaces['Frederick'].infantry['USA'], 1)
        self.assertEqual(state.deck.resolving[0]['card'], 84); self.assertEqual(state.deck.discard, [])
        self.assertTrue(any(x['base'] == -10 for x in receipt.details['sw_transactions']))

    def test_campaign_route_remains_five_or_seven_and_has_no_special_path_permission(self):
        state = position(); state.spaces['Cincinnati'].infantry['USA'] = 1; state.spaces['Falmouth'].pc = 'USA'
        seven = tuple('Cincinnati' if i % 2 == 0 else 'Falmouth' for i in range(8))
        plan = prepare_campaign_division_move(state, GRAPH, 'USA', 84, seven[0], 1, route(*seven))
        self.assertEqual(plan.movement_allowance, 7); execute(state, plan)
        other = position(); other.spaces['Cincinnati'].infantry['USA'] = 1
        with self.assertRaises(ValueError):
            prepare_campaign_division_move(other, GRAPH, 'USA', 84, seven[0], 1, route(*seven))
        other = position('CSA'); other.spaces['Jacksonville, AL'].infantry['CSA'] = 1
        edge = next(e for e in GRAPH.edges if {e['a'], e['b']} == {'Jacksonville, AL', 'Decatur, AL'})
        with self.assertRaises(ValueError):
            prepare_campaign_division_move(other, GRAPH, 'CSA', 84, 'Jacksonville, AL', 1,
                (MilitaryStep('move', 'Decatur, AL', edge['source_record_id'], 'special_path'),))

    def test_campaign_missing_response_and_stale_plan_do_not_modify_reserved_outer_card(self):
        state = position(); state.spaces['Cincinnati'].infantry['USA'] = 1
        plan = prepare_campaign_division_move(state, GRAPH, 'USA', 84, 'Cincinnati', 1,
                                              route('Cincinnati', 'Washington, OH'))
        before = state.to_dict()
        with self.assertRaises(RulesBlocked): execute_prepared_division_activation(state, GRAPH, plan)
        self.assertEqual(before, state.to_dict())
        state.spaces['Washington, OH'].pc = 'CSA'; before = state.to_dict()
        with self.assertRaises(RulesBlocked): execute(state, plan)
        self.assertEqual(before, state.to_dict())

    def test_campaign_actual_winning_battle_stops_division_and_does_not_convert_pc(self):
        state = position(); state.spaces['Washington, DC'].infantry['USA'] = 2
        state.spaces['Frederick'].infantry['CSA'] = 1; state.spaces['Frederick'].pc = 'CSA'
        state.spaces['Harpers Ferry'].pc = 'CSA'; state.dice_rng_state = random.Random(25).getstate()
        plan = prepare_campaign_division_move(state, GRAPH, 'USA', 84, 'Washington, DC', 2,
                                              route('Washington, DC', 'Frederick', 'Baltimore'))
        receipt = execute(state, plan)
        self.assertEqual(receipt.details['stopped'], 'battle_stop')
        self.assertEqual(receipt.details['endpoint'], 'Frederick')
        self.assertEqual(receipt.details['movement_spent'], 1)
        self.assertEqual(state.spaces['Frederick'].infantry, {'USA': 2, 'CSA': 0})
        self.assertEqual(state.spaces['Frederick'].pc, 'CSA')
        self.assertEqual(state.spaces['Baltimore'].infantry['USA'], 0)
        battles = [x for x in state.logs if x.get('kind') == 'battle']
        self.assertEqual(len(battles), 1); self.assertEqual(battles[0]['winner'], 'USA')
        self.assertEqual(state.deck.resolving[0]['card'], 84); self.assertEqual(state.deck.discard, [])

    def test_campaign_entry_into_enemy_state_pc_is_still_forbidden(self):
        state = position(); state.spaces['Murfreesboro'].infantry['USA'] = 1
        state.spaces['Murfreesboro'].pc = 'USA'; before = state.to_dict()
        with self.assertRaises(ValueError):
            prepare_campaign_division_move(state, GRAPH, 'USA', 84, 'Murfreesboro', 1,
                                            route('Murfreesboro', 'Nashville'))
        self.assertEqual(state.to_dict(), before)

    def test_campaign_enemy_fort_crossed_entry_still_blocks_atomically(self):
        state = position(); state.spaces['Manassas'].infantry['USA'] = 1
        state.spaces['Manassas'].pc = 'USA'
        state.spaces['Washington, DC'].pc = 'CSA'; state.spaces['Washington, DC'].fort = 'CSA'
        state.available_forts['USA'] += 1; state.available_forts['CSA'] -= 1
        plan = prepare_campaign_division_move(state, GRAPH, 'USA', 84, 'Manassas', 1,
                                              route('Manassas', 'Washington, DC'))
        before = state.to_dict()
        with self.assertRaises(ValueError): execute(state, plan)
        self.assertEqual(state.to_dict(), before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
