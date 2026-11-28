"""Already-paid Campaign naval components; partial activations, not games."""
from copy import deepcopy
from dataclasses import replace
import json
import random
import unittest

from src.simulation.campaign import CampaignActivation, CampaignActivationResult, CampaignLedger
from src.simulation.controller import initialize_dispatches, prepare_normal_dispatch
from src.simulation.graph import MapGraph
from src.simulation.naval_actions import (CampaignNavalPlan, prepare_campaign_naval_move,
    execute_prepared_naval_activation, prepare_naval_move, play_prepared_naval_move)
from src.simulation.runner import attach_known_map_properties
from src.simulation.services import RulesServices
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.turns import TurnDriver


GRAPH = MapGraph.load()


def fixture(side='USA', card=84, *, enemy_hand=(), reserve=True):
    # Real initial military inventory plus declared hand/PC fixture; not a
    # claim to reproduce the pilot's entire preceding Summer-turn history.
    state = new_1861_state(1484)
    attach_known_map_properties(state, GRAPH)
    state.phase = 'strategy'; state.current_side = side
    for number in (card,) + tuple(enemy_hand):
        state.deck.draw_pile.remove(number)
    state.hands[side] = [card]
    state.hands['CSA' if side == 'USA' else 'USA'] = list(enemy_hand)
    initialize_dispatches(state); prepare_normal_dispatch(state)
    if reserve:
        state.deck.reserve(side, card, 'EC', kind='normal')
    state.validate()
    services = RulesServices(state, GRAPH, local_connectivity_complete=True)
    services.enable_responses()
    return state, services


def reserve_activation(state, plan, *, identity='actual-nav-slot'):
    ledger = CampaignLedger(state, plan.side, plan.card_number)
    tokens = ledger.available_infantry(plan.origin)[:plan.infantry]
    activation = CampaignActivation(identity, {**plan.formation(), 'origin': plan.origin},
                                    tuple(tokens), movement_mode='naval')
    reaction = ledger.reserve_activation(state, activation)
    return ledger, activation, {'reaction_state': reaction, 'campaign_activation_id': identity}


def execute(state, services, plan, ledger, activation, context, *, battle=None, response=None):
    return execute_prepared_naval_activation(state, GRAPH, plan, services.supply,
        campaign_ledger=ledger, campaign_activation=activation,
        response=services.response_policy if response is None else response,
        battle=services.battle if battle is None else battle, context=context)


def set_dice(state, values):
    for seed in range(10000):
        rng = random.Random(seed); saved = rng.getstate()
        if [rng.randint(1, 6) for _ in values] == list(values):
            state.dice_rng_state = saved
            return
    raise AssertionError('No controlled actual dice prefix')


class CampaignNavalTests(unittest.TestCase):
    def test_exact_cairo_parkersburg_one_sp_no_second_payment_bonus_pc_or_dice(self):
        state, services = fixture()
        state.spaces['Parkersburg'].pc = 'CSA'
        plan = prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Cairo', 'Parkersburg', 1)
        self.assertIsInstance(plan, CampaignNavalPlan)
        self.assertEqual((), plan.route.running_guns)
        self.assertEqual((0, 0), (plan.guns_bonus, plan.assault_bonus))
        self.assertEqual(plan.pre_state_hash, plan.reserved_state_hash)
        ledger, activation, context = reserve_activation(state, plan)
        before_deck = state.deck.to_dict(); before_dispatch = deepcopy(state.dispatch_state)
        before_dice = state.dice_rng_state; before_sw = deepcopy(state.sw)
        before_pc = {n: s.pc for n, s in state.spaces.items()}
        before_sp = state.total_infantry('USA')
        receipt = execute(state, services, plan, ledger, activation, context)
        self.assertEqual('Parkersburg', receipt.details['endpoint'])
        self.assertEqual([], receipt.details['steps_executed'])
        self.assertEqual([], receipt.details['rolls'])
        self.assertEqual((0, 1), (state.spaces['Cairo'].infantry['USA'], state.spaces['Parkersburg'].infantry['USA']))
        self.assertEqual('CSA', state.spaces['Parkersburg'].pc)
        self.assertEqual(before_sp, state.total_infantry('USA'))
        self.assertEqual(before_pc, {n: s.pc for n, s in state.spaces.items()})
        self.assertEqual(before_deck, state.deck.to_dict())
        self.assertEqual(json.dumps(before_dispatch, sort_keys=True), json.dumps(state.dispatch_state, sort_keys=True))
        self.assertEqual(before_dice, state.dice_rng_state); self.assertEqual(before_sw, state.sw)
        self.assertEqual({'USA': 0, 'CSA': 0}, state.normal_round)
        self.assertEqual(0, state.strategy_round)
        self.assertEqual(84, state.deck.resolving[0]['card'])
        self.assertEqual(1, ledger.slots_used); self.assertEqual(1, ledger.naval_moves)
        ledger.finish_activation(state, activation, CampaignActivationResult(receipt,
            infantry_updates=tuple((token, 'Parkersburg') for token in activation.infantry_tokens)))
        ledger.assert_infantry_positions(state)
        self.assertEqual(2, ledger.slots_remaining)
        identities = {r['key'][-1] for r in state.logs if r.get('kind') == 'response_move_state'}
        self.assertEqual({activation.id}, identities)

    def test_preparation_requires_actual_outer_reserved_campaign_ec(self):
        state, _ = fixture(reserve=False)
        before = state.canonical_hash()
        with self.assertRaises(ValueError):
            prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Cairo', 'Parkersburg', 1)
        self.assertEqual(before, state.canonical_hash())
        state.deck.reserve('USA', 84, 'OC', kind='normal')
        with self.assertRaises(ValueError):
            prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Cairo', 'Parkersburg', 1)
        state, _ = fixture(card=58)
        with self.assertRaises(ValueError):
            prepare_campaign_naval_move(state, GRAPH, 'USA', 58, 'Cairo', 'Parkersburg', 1)

    def test_real_reserved_slot_and_exact_components_are_mandatory_not_a_boolean(self):
        state, services = fixture()
        plan = prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Cairo', 'Parkersburg', 1)
        ledger, activation, context = reserve_activation(state, plan)
        before = state.canonical_hash()
        with self.assertRaises(RulesBlocked):
            execute_prepared_naval_activation(state, GRAPH, plan, services.supply,
                context={**context, 'campaign_slot_reserved': True}, response=services.response_policy)
        self.assertEqual(before, state.canonical_hash())
        forged = replace(activation, infantry_tokens=('infantry:Frederick:1',))
        with self.assertRaises(RulesBlocked):
            execute(state, services, plan, ledger, forged, context)
        self.assertEqual(before, state.canonical_hash())
        with self.assertRaises(RulesBlocked):
            execute(state, services, plan, ledger, activation, {})
        self.assertEqual(before, state.canonical_hash())

    def test_second_naval_slot_and_reused_components_stay_used(self):
        state, services = fixture()
        plan = prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Cairo', 'Parkersburg', 1)
        ledger, activation, context = reserve_activation(state, plan)
        receipt = execute(state, services, plan, ledger, activation, context)
        ledger.finish_activation(state, activation, CampaignActivationResult(receipt,
            infantry_updates=tuple((token, 'Parkersburg') for token in activation.infantry_tokens)))
        second = prepare_campaign_naval_move(state, GRAPH, 'USA', 84,
                    'Fort Monroe', 'Annapolis', 1, general='Butler')
        second_tokens = ledger.available_infantry('Fort Monroe')[:1]
        second_activation = CampaignActivation('extra-nav-slot', {**second.formation(), 'origin': second.origin},
                                               second_tokens, movement_mode='naval')
        before = state.canonical_hash()
        with self.assertRaises(ValueError):
            ledger.reserve_activation(state, second_activation)
        self.assertEqual(before, state.canonical_hash())
        self.assertFalse(ledger.available_infantry('Parkersburg'))
        with self.assertRaises(RulesBlocked):
            execute(state, services, plan, ledger, activation, context)
        self.assertEqual(before, state.canonical_hash())

    def test_campaign_running_guns_has_no_admiral_bonus_and_failed_slot_is_used(self):
        state, services = fixture(); set_dice(state, (3,))
        plan = prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Cairo', 'Clarksville, TN', 1)
        self.assertEqual(('Dover, TN',), plan.route.running_guns)
        ledger, activation, context = reserve_activation(state, plan)
        before_deck = state.deck.to_dict(); before_sp = state.total_infantry('USA')
        receipt = execute(state, services, plan, ledger, activation, context)
        self.assertEqual('running_guns_failed', receipt.details['stopped'])
        self.assertEqual('Cairo', receipt.details['endpoint'])
        self.assertEqual(0, receipt.details['rolls'][0]['modifier'])
        self.assertFalse(receipt.details['rolls'][0]['succeeded'])
        self.assertEqual(before_deck, state.deck.to_dict()); self.assertEqual(before_sp, state.total_infantry('USA'))
        ledger.finish_activation(state, activation, CampaignActivationResult(receipt,
            infantry_updates=tuple((token, 'Cairo') for token in activation.infantry_tokens)))
        self.assertFalse(ledger.available_infantry('Cairo'))
        self.assertEqual(1, ledger.naval_moves)

    def test_campaign_actual_guns_success_and_torpedo_modifier(self):
        for die, torpedo, success in ((4, False, True), (4, True, False), (5, True, True)):
            with self.subTest(die=die, torpedo=torpedo):
                state, services = fixture()
                if torpedo:
                    state.spaces['Dover, TN'].naval_weapons = {'torpedoes': 'CSA'}
                set_dice(state, (die,))
                plan = prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Cairo', 'Clarksville, TN', 1)
                ledger, activation, context = reserve_activation(state, plan)
                receipt = execute(state, services, plan, ledger, activation, context)
                self.assertEqual(-int(torpedo), receipt.details['rolls'][0]['modifier'])
                self.assertEqual(success, receipt.details['rolls'][0]['succeeded'])
                self.assertEqual(int(success), state.spaces['Clarksville, TN'].infantry['USA'])

    def test_campaign_real_amphibious_crt_no_porter_bonus_and_actual_token_loss(self):
        state, services = fixture()
        state.spaces['Washington, DC'].infantry['USA'] -= 1
        state.spaces['Fort Monroe'].infantry['USA'] += 1
        set_dice(state, (1, 1))
        plan = prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Fort Monroe', 'Fort Fisher', 2)
        ledger, activation, context = reserve_activation(state, plan)
        receipt = execute(state, services, plan, ledger, activation, context)
        detail = next(e['details'] for e in receipt.details['entries'] if e['kind'] == 'amphibious_battle')
        self.assertEqual(-2, detail['drm']['amphibious_category']['net_capped'])
        self.assertEqual(1, state.spaces['Fort Fisher'].infantry['USA'])
        self.assertEqual('CSA', state.spaces['Fort Fisher'].control)
        tokens = activation.infantry_tokens
        ledger.finish_activation(state, activation, CampaignActivationResult(receipt,
            infantry_updates=((tokens[0], 'Fort Fisher'), (tokens[1], None))))
        self.assertEqual(1, len(ledger.losses))
        self.assertTrue(any(r.get('decisions') == [{'action': 'battle_finished', 'winner': 'USA'}]
                            for r in state.logs if r.get('kind') == 'response_move_state'))
        self.assertEqual([], state.deck.discard)
        self.assertEqual({'USA': 0, 'CSA': 0}, state.normal_round)

    def test_campaign_cannot_be_cancelled_by_severe_storms_ordinary_oc_window(self):
        state, services = fixture(enemy_hand=(112,))
        plan = prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Cairo', 'Parkersburg', 1)
        ledger, activation, context = reserve_activation(state, plan)
        receipt = execute(state, services, plan, ledger, activation, context)
        self.assertEqual('completed', receipt.details['stopped'])
        self.assertEqual([112], state.hands['CSA'])
        self.assertEqual([], state.deck.removed)

    def test_campaign_eliminated_naval_force_reports_actual_loss_without_destination(self):
        state, services = fixture(); set_dice(state, (1, 6))
        plan = prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Fort Monroe', 'Fort Fisher', 1)
        ledger, activation, context = reserve_activation(state, plan)
        receipt = execute(state, services, plan, ledger, activation, context)
        self.assertIsNone(receipt.details['endpoint'])
        self.assertIsNone(receipt.details['formation'])
        self.assertEqual(0, state.spaces['Fort Monroe'].infantry['USA'])
        self.assertEqual(0, state.spaces['Fort Fisher'].infantry['USA'])
        ledger.finish_activation(state, activation, CampaignActivationResult(receipt,
            infantry_updates=tuple((token, None) for token in activation.infantry_tokens)))
        self.assertEqual(1, len(ledger.losses))
        self.assertEqual({'USA': 0, 'CSA': 0}, state.normal_round)

    def test_confederate_campaign_riverine_still_carries_only_one_infantry(self):
        state, services = fixture('CSA')
        plan = prepare_campaign_naval_move(state, GRAPH, 'CSA', 84, 'Dover, TN', 'Clarksville, TN', 1)
        ledger, activation, context = reserve_activation(state, plan)
        receipt = execute(state, services, plan, ledger, activation, context)
        self.assertEqual('Clarksville, TN', receipt.details['endpoint'])
        self.assertEqual((0, 0), (plan.guns_bonus, plan.assault_bonus))
        self.assertEqual(1, state.spaces['Clarksville, TN'].infantry['CSA'])
        self.assertEqual([], receipt.details['rolls'])
        with self.assertRaises(ValueError):
            prepare_campaign_naval_move(state, GRAPH, 'CSA', 84, 'Clarksville, TN', 'Dover, TN', 1, general='J. Johnston')

    def test_late_material_failure_rolls_back_response_dice_state_and_outer_card(self):
        state, services = fixture()
        state.spaces['Washington, DC'].infantry['USA'] -= 1
        state.spaces['Cairo'].infantry['USA'] += 1
        state.spaces['Columbus, KY'].infantry['CSA'] = 0
        set_dice(state, (1, 1))
        plan = prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Cairo', 'Columbus, KY', 2)
        ledger, activation, context = reserve_activation(state, plan)
        before = state.canonical_hash(); before_ledger = deepcopy(ledger.__dict__)
        def missing(work, force, a, b, runtime):
            rng = random.Random(); rng.setstate(work.dice_rng_state)
            rng.randint(1, 6); work.dice_rng_state = rng.getstate()
            raise RulesBlocked('Declared missing actual consequence after tentative dice', subsystem='test_campaign_late')
        with self.assertRaises(RulesBlocked):
            execute(state, services, plan, ledger, activation, context, battle=missing)
        self.assertEqual(before, state.canonical_hash()); self.assertEqual(before_ledger, ledger.__dict__)

    def test_actual_ordinary_force_caps_source_support_and_distinct_entry_points(self):
        state, services = fixture()
        with self.assertRaises(ValueError):
            prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Washington, DC', 'Annapolis', 4)
        state.spaces['Washington, DC'].infantry['USA'] -= 3
        state.spaces['Pittsburgh'].infantry['USA'] += 3
        with self.assertRaises(RulesBlocked) as caught:
            prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Washington, DC', 'Annapolis', 2)
        self.assertEqual('naval_army_elimination', caught.exception.subsystem)
        plan = prepare_campaign_naval_move(state, GRAPH, 'USA', 84, 'Cairo', 'Parkersburg', 1)
        before = state.canonical_hash()
        with self.assertRaises(ValueError):
            play_prepared_naval_move(TurnDriver(state), GRAPH, plan, response=services.response_policy)
        self.assertEqual(before, state.canonical_hash())


if __name__ == '__main__':
    unittest.main(verbosity=2)
