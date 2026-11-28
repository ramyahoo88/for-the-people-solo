"""Actual Campaign outer payment and source component-accounting fixtures."""
from copy import deepcopy
import json
import unittest

from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.turns import TurnDriver, EffectReceipt
from src.simulation.controller import initialize_dispatches
from src.simulation.responses import MoveWindow, response_options, apply_response
from src.simulation.campaign import CampaignLedger, CampaignActivation, CampaignActivationResult, play_campaign


def state_fixture(card=85):
    s = new_1861_state(7)
    # Source-grounded constructed position from the earlier pass07 witness.
    # This is not a campaign history or a full military executor.
    for n, space in s.spaces.items():
        space.infantry['CSA'] = 0
        for general in list(space.generals):
            if s.generals[general]['side'] == 'CSA':
                space.generals.remove(general)
                s.generals[general].update(status='future', space=None, revealed=False)
    for name, location in [('Lee', 'Manassas'), ('Longstreet', 'Manassas'), ('Ewell', 'Richmond')]:
        s.generals[name].update(status='map', space=location, revealed=True)
        s.spaces[location].generals.append(name)
    s.spaces['Manassas'].infantry['CSA'] = 6
    s.spaces['Richmond'].infantry['CSA'] = 4
    s.spaces['Manassas'].army = 'Army of Northern Virginia'
    s.armies['Army of Northern Virginia'] = {'side': 'CSA', 'space': 'Manassas', 'commander': 'Lee', 'subordinates': ['Longstreet'], 'cavalry': []}
    s.phase = 'strategy'; s.current_side = 'CSA'
    for n in (card, 12, 15, 1, 68):
        s.deck.draw_pile.remove(n)
    s.hands['CSA'] = [card, 12, 15]; s.hands['USA'] = [1, 68]
    initialize_dispatches(s)
    s.objectives['CSA'] = {'target': 'Culpepper', 'plays_remaining': 2}
    s.validate()
    return s, TurnDriver(s)


def army(ledger, activation='first'):
    tokens = ledger.available_infantry('Manassas')[:6]
    return CampaignActivation(activation,
        {'kind': 'ARMY', 'side': 'CSA', 'origin': 'Manassas', 'commander': 'Lee',
         'army': 'Army of Northern Virginia', 'infantry': 6, 'generals': ('Lee', 'Longstreet'), 'cavalry': ()}, tokens)


def corps(ledger, activation='second'):
    return CampaignActivation(activation,
        {'kind': 'CORPS', 'side': 'CSA', 'origin': 'Richmond', 'commander': 'Ewell',
         'army': None, 'infantry': 3, 'generals': ('Ewell',), 'cavalry': ()}, ledger.available_infantry('Richmond')[:3])


class CampaignTests(unittest.TestCase):
    def test_cancelled_first_activation_components_used_second_distinct_corps(self):
        s, driver = state_fixture()
        dispatch_before = deepcopy(s.dispatch_state); total = s.total_infantry('CSA')
        callbacks = []
        def select(view, data):
            self.assertNotIn('hands', view); self.assertEqual(view['opponent_card_count'], 2 if not data['activations'] else 1)
            self.assertNotIn(1, view['own_hand'])
            ledger = holder['ledger'] if data['activations'] else None
            if not data['activations']:
                # The same token identities are exposed in the actual ledger.
                temporary = CampaignLedger(s, 'CSA', 85)
                return army(temporary)
            return corps(ledger)
        holder = {}
        def execute(work, activation, reaction, ledger):
            holder['ledger'] = ledger; callbacks.append(activation.id)
            self.assertFalse(reaction.ordinary_interception_used)
            if activation.id == 'first':
                w = MoveWindow(activation.id, 'CSA', 'activation', 'land', 85, 'EC', commander='Lee', origin='Manassas', destination='Culpepper')
                options = response_options(work.public_view('USA'), 'USA', w)
                out = apply_response(TurnDriver(work), 'USA', options[0], w)
                self.assertTrue(out.cancelled)
                self.assertRaises(ValueError, ledger.reserve_activation, work, army(ledger, 'retry-used'))
                return CampaignActivationResult(EffectReceipt('cancelled-Lee', ('4.25', '4.31')), True)
            # This callback's relocation is a fixed source-grounded ledger
            # witness. Full movement legality belongs to military.py integration.
            work.spaces['Richmond'].infantry['CSA'] -= 3
            work.spaces['Manassas'].infantry['CSA'] += 3
            work.spaces['Richmond'].generals.remove('Ewell')
            work.spaces['Manassas'].generals.append('Ewell')
            work.generals['Ewell']['space'] = 'Manassas'
            work.armies['Army of Northern Virginia']['subordinates'].append('Ewell')
            work.validate()
            return CampaignActivationResult(EffectReceipt('source-ledger-Ewell-reinforcement', ('4.31', '5.35')),
                infantry_updates=tuple((t, 'Manassas') for t in activation.infantry_tokens))
        receipt = play_campaign(driver, 'CSA', 85, select, execute)
        self.assertEqual(callbacks, ['first', 'second'])
        self.assertEqual(s.spaces['Richmond'].infantry['CSA'], 1)
        self.assertEqual(s.spaces['Manassas'].infantry['CSA'], 9)
        self.assertEqual(s.total_infantry('CSA'), total)
        self.assertEqual(s.hands['CSA'], [12, 15]); self.assertEqual(s.hands['USA'], [68])
        self.assertEqual(set(s.deck.discard), {1, 85}); self.assertEqual(s.deck.draws, 0)
        self.assertEqual(s.normal_round, {'USA': 0, 'CSA': 1}); self.assertEqual(s.current_side, 'USA')
        self.assertEqual(s.objectives['CSA']['plays_remaining'], 1)
        self.assertEqual(json.dumps(s.dispatch_state, sort_keys=True), json.dumps(dispatch_before, sort_keys=True))
        data = receipt.details['campaign_ledger']
        self.assertEqual(data['slots_used'], 2); self.assertEqual(len(data['used_components']), 13)
        self.assertTrue(data['activations'][0]['cancelled'])

    def test_minor_and_major_have_actual_slots(self):
        for card, expected in [(85, 2), (83, 3), (84, 3), (121, 2)]:
            s, _ = state_fixture(card)
            ledger = CampaignLedger(s, 'CSA', card)
            self.assertEqual(ledger.slots_remaining, expected)

    def test_used_infantry_remains_used_after_merge(self):
        s, _ = state_fixture(); ledger = CampaignLedger(s, 'CSA', 85)
        first = army(ledger); ledger.reserve_activation(s, first)
        ledger.finish_activation(s, first, CampaignActivationResult(EffectReceipt('cancel', ('4.31',)), True))
        second = corps(ledger); ledger.reserve_activation(s, second)
        s.spaces['Richmond'].infantry['CSA'] -= 3; s.spaces['Manassas'].infantry['CSA'] += 3
        ledger.finish_activation(s, second, CampaignActivationResult(EffectReceipt('join', ('4.31',)),
            infantry_updates=tuple((t, 'Manassas') for t in second.infantry_tokens)))
        self.assertEqual(ledger.available_infantry('Manassas'), ())

    def test_naval_slot_limit_and_special_army_consumes_whole_campaign(self):
        s, _ = state_fixture(); ledger = CampaignLedger(s, 'CSA', 85)
        activation = replace_activation(army(ledger), movement_mode='naval')
        ledger.reserve_activation(s, activation)
        ledger.finish_activation(s, activation, CampaignActivationResult(EffectReceipt('naval-cancelled', ('4.31', '4.32')), True))
        self.assertRaises(ValueError, ledger.reserve_activation, s, replace_activation(corps(ledger), movement_mode='naval'))
        s, _ = state_fixture(); ledger = CampaignLedger(s, 'CSA', 85)
        activation = replace_activation(army(ledger), movement_mode='special_army_naval', special_army_naval=True)
        self.assertRaises(ValueError, ledger.reserve_activation, s, activation)
        s.deck.draw_pile.append(s.hands['CSA'].pop(0)); s.deck.draw_pile.remove(85); s.hands['USA'].append(85)
        old = 'McDowell'; new = 'McClellan'; location = 'Washington, DC'; marker = 'Army of the Potomac'
        s.spaces[location].generals.remove(old); s.generals[old].update(status='future', space=None, revealed=False)
        s.spaces[location].generals.append(new); s.generals[new].update(status='map', space=location, revealed=True)
        s.armies[marker]['commander'] = new
        ledger = CampaignLedger(s, 'USA', 85)
        activation = CampaignActivation('special', {'kind': 'ARMY', 'side': 'USA', 'origin': location,
            'commander': new, 'army': marker, 'infantry': 5, 'generals': (new,), 'cavalry': ()},
            ledger.available_infantry(location), 'special_army_naval', True)
        ledger.reserve_activation(s, activation)
        self.assertEqual(ledger.slots_remaining, 0)
        self.assertRaises(ValueError, ledger.reserve_activation, s, corps(ledger))
        # Real6.15 geography/route still belongs to the full naval handler.

    def test_duplicate_component_zero_force_and_wrong_origin_rejected(self):
        s, _ = state_fixture(); ledger = CampaignLedger(s, 'CSA', 85)
        first = army(ledger)
        self.assertRaises(ValueError, ledger.reserve_activation, s, replace_activation(first, infantry_tokens=(first.infantry_tokens[0],) * 6))
        bad = {**first.formation, 'origin': 'Richmond'}
        self.assertRaises(ValueError, ledger.reserve_activation, s, replace_activation(first, formation=bad))
        empty = {**first.formation, 'infantry': 0}
        self.assertRaises(ValueError, ledger.reserve_activation, s, replace_activation(first, formation=empty, infantry_tokens=()))

    def test_missing_sp_consequence_handler_rolls_back_entire_outer_card_and_response(self):
        s, d = state_fixture(); before = s.canonical_hash()
        def select(view, ledger):
            return army(CampaignLedger(s, 'CSA', 85))
        def execute(work, activation, reaction, ledger):
            work.spaces['Manassas'].infantry['CSA'] -= 1
            work.spaces['Strasburg'].infantry['CSA'] += 1
            return CampaignActivationResult(EffectReceipt('missing-token-consequences', ('4.31',)))
        self.assertRaises(RulesBlocked, play_campaign, d, 'CSA', 85, select, execute)
        self.assertEqual(s.canonical_hash(), before)

    def test_real_loss_tokens_never_recreated_and_unused_survivors_still_available(self):
        s, _ = state_fixture(); ledger = CampaignLedger(s, 'CSA', 85); activation = army(ledger)
        ledger.reserve_activation(s, activation)
        lost = activation.infantry_tokens[0]; s.spaces['Manassas'].infantry['CSA'] -= 1
        ledger.finish_activation(s, activation, CampaignActivationResult(EffectReceipt('one-actual-loss', ('7.31',)),
            infantry_updates=((lost, None),)))
        self.assertIn(lost, ledger.losses)
        self.assertEqual(len(ledger.available_infantry('Richmond')), 4)
        self.assertEqual(ledger.infantry_positions[lost], None)

    def test_pickups_claim_fresh_tokens_when_reached_and_keep_drops_used(self):
        s, _ = state_fixture(); ledger = CampaignLedger(s, 'CSA', 85); activation = army(ledger)
        ledger.reserve_activation(s, activation)
        pickup = ledger.available_infantry('Richmond')[:2]
        ledger.claim_pickup(s, activation.id, 'Richmond', infantry_tokens=pickup)
        self.assertFalse(any(t in ledger.available_infantry('Richmond') for t in pickup))
        # Source Army is fixed here; exact movement supplied by operation caller.
        s.spaces['Richmond'].infantry['CSA'] -= 2; s.spaces['Manassas'].infantry['CSA'] += 2
        ledger.finish_activation(s, activation, CampaignActivationResult(EffectReceipt('pickup-consequences', ('4.31', '5.15')),
            infantry_updates=tuple((t, 'Manassas') for t in pickup)))
        self.assertEqual(ledger.available_infantry('Manassas'), ())

    def test_future_pickup_never_claimed_when_activation_cancelled(self):
        s, _ = state_fixture(); ledger = CampaignLedger(s, 'CSA', 85); activation = army(ledger)
        ledger.reserve_activation(s, activation)
        ledger.finish_activation(s, activation, CampaignActivationResult(EffectReceipt('cancel-before-pickup', ('4.25',)), True))
        self.assertEqual(len(ledger.available_infantry('Richmond')), 4)


def replace_activation(activation, **kwargs):
    from dataclasses import replace
    return replace(activation, **kwargs)


if __name__ == '__main__':
    unittest.main()
