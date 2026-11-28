"""Live selected Campaign contracts; controlled positions, not games."""
from copy import deepcopy
from dataclasses import asdict
import json
import random
import unittest

from src.simulation.battle import resolve_land_battle
from src.simulation.campaign_live import play_campaign_land
from src.simulation.controller import initialize_dispatches, prepare_normal_dispatch
from src.simulation.graph import MapGraph
from src.simulation.military import MilitaryStep
from src.simulation.response_policy import ResponsePolicy
from src.simulation.runner import attach_known_map_properties
from src.simulation.services import RulesServices
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.turns import TurnDriver


GRAPH = MapGraph.load()


def fixture(side='USA', card=85, enemy_hand=()):
    s = new_1861_state(1401)
    attach_known_map_properties(s, GRAPH)
    for space in s.spaces.values():
        space.infantry = {'USA': 0, 'CSA': 0}
        space.generals = []; space.cavalry = []; space.army = None; space.fort = None
    s.armies = {}; s.cavalry = {}; s.available_forts = {'USA': 12, 'CSA': 6}
    for g in s.generals.values():
        g.update(status='future', space=None, arrival_turn=None, revealed=False)
    s.phase = 'strategy'; s.current_side = side
    s.deck.draw_pile.remove(card); s.hands[side] = [card]
    enemy = 'CSA' if side == 'USA' else 'USA'
    for number in enemy_hand:
        s.deck.draw_pile.remove(number)
    s.hands[enemy] = list(enemy_hand)
    initialize_dispatches(s); prepare_normal_dispatch(s)
    return s


def put(s, general, place, infantry, *, army=None, companions=(), cavalry=()):
    side = s.generals[general]['side']
    s.spaces[place].infantry[side] += infantry
    s.spaces[place].pc = side
    names = (general,) + tuple(companions) + tuple(c for c in cavalry if c != general)
    for name in names:
        s.generals[name].update(status='map', space=place, revealed=True)
        s.spaces[place].generals.append(name)
    for c in cavalry:
        s.spaces[place].cavalry.append(c)
        s.cavalry[c] = {'side': side, 'space': place, 'general': c, 'sp': 1}
    if army:
        s.spaces[place].army = army
        s.armies[army] = {'side': side, 'space': place, 'commander': general,
            'subordinates': list(names[1:]), 'cavalry': list(cavalry), 'elite': 0}


def move(a, b):
    edges = [e for e in GRAPH.edges if {e['a'], e['b']} == {a, b}
             and e.get('ordinary_strategy_movement') is not False
             and ('rail' in e['modes'] or 'road' in e['modes'])]
    e = sorted(edges, key=lambda x: x['source_record_id'])[0]
    return MilitaryStep('move', b, e['source_record_id'],
                        'rail' if 'rail' in e['modes'] else 'road')


def payload(commander, infantry, *steps, **extra):
    return {'kind': 'CORPS', 'commander': commander, 'infantry': infantry,
            'steps': steps, **extra}


def services(s):
    provider = RulesServices(s, GRAPH, local_connectivity_complete=True)
    provider.enable_responses()
    return provider


def play(s, selector, provider=None, **extra):
    p = provider or services(s)
    return play_campaign_land(TurnDriver(s), GRAPH, s.current_side,
        s.hands[s.current_side][0], selector, p.supply, crossing=p.crossing,
        response=p.response_policy, battle=p.battle, **extra)


def two_corps(s):
    put(s, 'Burnside', 'Cincinnati', 1)
    put(s, 'Butler', 'Washington, DC', 1)
    s.spaces['Falmouth'].pc = 'USA'
    return [
        payload('Burnside', 1, move('Cincinnati', 'Falmouth')),
        payload('Butler', 1, move('Washington, DC', 'Frederick')),
    ]


def select_sequence(choices, seen=None):
    def selector(view, ledger):
        if seen is not None:
            seen.append((deepcopy(view), deepcopy(ledger)))
        return choices[len(ledger['activations'])]
    return selector


def seed_rolls(s, values):
    for seed in range(100000):
        rng = random.Random(seed)
        before = rng.getstate()
        if [rng.randint(1, 6) for _ in values] == list(values):
            s.dice_rng_state = before
            return
    raise AssertionError('No fixture dice prefix')


class LiveCampaignTests(unittest.TestCase):
    def test_two_actual_distinct_corps_one_outer_payment_and_same_dispatch(self):
        s = fixture(); choices = two_corps(s); seen = []
        before_dispatch = deepcopy(s.dispatch_state); before_dice = s.dice_rng_state
        s.validate()
        r = play(s, select_sequence(choices, seen))
        self.assertEqual(s.generals['Burnside']['space'], 'Falmouth')
        self.assertEqual(s.generals['Butler']['space'], 'Frederick')
        self.assertEqual(s.deck.discard, [85]); self.assertEqual(s.deck.draws, 0)
        self.assertEqual(s.normal_round, {'USA': 1, 'CSA': 0})
        self.assertEqual(s.strategy_round, 1); self.assertEqual(s.dispatch_state, before_dispatch)
        self.assertEqual(s.dice_rng_state, before_dice)
        self.assertEqual(r.details['campaign_ledger']['slots_used'], 2)
        self.assertEqual([x[0]['normal_round']['USA'] for x in seen], [0, 0])
        self.assertEqual(seen[0][0]['face_up_dispatch'], seen[1][0]['face_up_dispatch'])
        self.assertEqual(seen[1][0]['generals']['Burnside']['space'], 'Falmouth')
        self.assertNotEqual(r.details['selections'][0]['own_public_view_hash'],
                            r.details['selections'][1]['own_public_view_hash'])
        move_ids = {row['key'][-1] for row in s.logs if row.get('kind') == 'response_move_state'}
        self.assertEqual(len(move_ids), 2)

    def test_major_campaign_executes_three_different_forces_without_extra_actions(self):
        s = fixture(card=83); choices = two_corps(s)
        put(s, 'Halleck', 'Pittsburgh', 1)
        choices.append(payload('Halleck', 1, move('Pittsburgh', 'Uniontown')))
        r = play(s, select_sequence(choices))
        self.assertEqual(r.details['campaign_ledger']['slots_used'], 3)
        self.assertEqual(s.total_infantry('USA'), 3)
        self.assertEqual(s.generals['Halleck']['space'], 'Uniontown')
        self.assertEqual(s.deck.discard, [83]); self.assertEqual(s.normal_round['USA'], 1)

    def test_real_empty_haversacks_cancel_then_actual_ewell_recomputes(self):
        s = fixture('CSA', enemy_hand=(1,))
        put(s, 'Lee', 'Manassas', 6, army='Army of Northern Virginia', companions=('Longstreet',))
        put(s, 'Ewell', 'Richmond', 4)
        s.spaces['Hanover'].infantry['CSA'] = 2
        first = payload('Lee', 6, move('Manassas', 'Culpepper'),
            move('Culpepper', 'Gordonsville'), move('Gordonsville', 'Hanover'),
            MilitaryStep('transfer', pickup_infantry=2),
            kind='ARMY', army='Army of Northern Virginia')
        seen = []
        def selector(view, ledger):
            seen.append((deepcopy(view), deepcopy(ledger)))
            if not ledger['activations']:
                return first
            self.assertEqual(view['opponent_card_count'], 0)
            self.assertEqual(view['spaces']['Manassas']['infantry']['CSA'], 6)
            self.assertTrue(ledger['activations'][0]['cancelled'])
            fresh_hanover = [t for t,p in ledger['infantry_positions'].items()
                              if p == 'Hanover' and t not in ledger['used_components']]
            self.assertEqual(len(fresh_hanover), 2)
            return payload('Ewell', 3, move('Richmond', 'Hanover'),
                move('Hanover', 'Fredericksburg'), move('Fredericksburg', 'Manassas'))
        r = play(s, selector)
        self.assertEqual(s.spaces['Manassas'].infantry['CSA'], 9)
        self.assertEqual(s.spaces['Richmond'].infantry['CSA'], 1)
        self.assertEqual(s.spaces['Hanover'].infantry['CSA'], 2)
        self.assertEqual(s.generals['Ewell']['space'], 'Manassas')
        self.assertEqual(set(s.deck.discard), {1,85})
        self.assertEqual(s.normal_round, {'USA': 0, 'CSA': 1})
        self.assertEqual(len(r.details['activations'][0]['pickups']), 0)
        self.assertEqual(len(seen), 2)

    def test_used_general_rejected_even_with_fresh_infantry_at_destination(self):
        s = fixture(); put(s, 'Burnside', 'Cincinnati', 1)
        s.spaces['Falmouth'].infantry['USA'] = 1; s.spaces['Falmouth'].pc = 'USA'
        choices = [payload('Burnside', 1, move('Cincinnati', 'Falmouth')),
                   payload('Burnside', 1, move('Falmouth', 'Lexington, KY'))]
        before = s.canonical_hash()
        with self.assertRaises(ValueError):
            play(s, select_sequence(choices))
        self.assertEqual(s.canonical_hash(), before)

    def test_used_infantry_cannot_be_made_fresh_by_an_unused_general(self):
        s = fixture(); put(s, 'Burnside', 'Cincinnati', 1)
        put(s, 'Butler', 'Falmouth', 1)
        choices = [payload('Burnside', 1, move('Cincinnati', 'Falmouth')),
                   payload('Butler', 2, move('Falmouth', 'Lexington, KY'))]
        before = s.canonical_hash()
        with self.assertRaises(RulesBlocked) as error:
            play(s, select_sequence(choices))
        self.assertEqual(error.exception.subsystem, 'campaign_used_components')
        self.assertEqual(s.canonical_hash(), before)

    def test_pickup_drop_and_nonactive_infantry_residuals_match_actual_board(self):
        s = fixture(); put(s, 'Burnside', 'Cincinnati', 3)
        put(s, 'McClellan', 'Falmouth', 3); put(s, 'Grant', 'Washington, DC', 1)
        s.spaces['Lexington, KY'].pc = 'USA'
        choices = [payload('Burnside', 3, move('Cincinnati', 'Falmouth'),
            MilitaryStep('transfer', drop_infantry=1, pickup_infantry=2,
                         pickup_generals=('McClellan',)),
            move('Falmouth', 'Lexington, KY')),
            payload('Grant', 1, move('Washington, DC', 'Frederick'))]
        r = play(s, select_sequence(choices))
        ledger = r.details['campaign_ledger']
        self.assertEqual(s.spaces['Falmouth'].infantry['USA'], 2)
        self.assertEqual(s.spaces['Lexington, KY'].infantry['USA'], 4)
        self.assertEqual(s.total_infantry('USA'), 7)
        first = ledger['activations'][0]
        self.assertEqual(len(first['infantry_tokens']), 5)
        self.assertEqual(sum(p == 'Falmouth' for t,p in first['infantry_updates']), 1)
        self.assertEqual(sum(p == 'Lexington, KY' for t,p in first['infantry_updates']), 4)
        remaining_fresh = [t for t,p in ledger['infantry_positions'].items()
                           if p == 'Falmouth' and t not in ledger['used_components']]
        self.assertEqual(len(remaining_fresh), 1)
        self.assertIn('general:McClellan', ledger['used_components'])
        self.assertEqual(ledger['losses'], [])

    def test_cavalry_pickup_also_uses_its_linked_general(self):
        s = fixture(); put(s, 'Burnside', 'Cincinnati', 2)
        put(s, 'Pleasonton', 'Falmouth', 0, cavalry=('Pleasonton',))
        put(s, 'Grant', 'Washington, DC', 1); s.spaces['Lexington, KY'].pc = 'USA'
        choices = [payload('Burnside', 2, move('Cincinnati', 'Falmouth'),
            MilitaryStep('transfer', pickup_cavalry=('Pleasonton',)),
            move('Falmouth', 'Lexington, KY')),
            payload('Grant', 1, move('Washington, DC', 'Frederick'))]
        r = play(s, select_sequence(choices))
        ledger = r.details['campaign_ledger']
        self.assertIn('cavalry:Pleasonton', ledger['used_components'])
        self.assertIn('general:Pleasonton', ledger['used_components'])
        self.assertEqual(s.cavalry['Pleasonton']['space'], 'Lexington, KY')
        self.assertEqual(s.generals['Pleasonton']['space'], 'Lexington, KY')
        self.assertEqual(s.total_infantry('USA'), 3)

    def test_actual_independent_cavalry_activation_uses_no_infantry_token(self):
        s = fixture('CSA'); put(s, 'Ewell', 'Richmond', 1)
        put(s, 'Stuart', 'Winchester, VA', 0, cavalry=('Stuart',))
        choices = [payload('Ewell', 1, move('Richmond', 'Hanover')),
            payload('Stuart', 0, move('Winchester, VA', 'Strasburg'),
                    kind='CAVALRY', cavalry=('Stuart',))]
        r = play(s, select_sequence(choices))
        last = r.details['campaign_ledger']['activations'][1]
        self.assertEqual(last['infantry_tokens'], ())
        self.assertEqual(s.cavalry['Stuart']['space'], 'Strasburg')
        self.assertEqual(s.total_infantry('CSA'), 1)

    def test_real_battle_losses_are_active_tokens_and_next_choice_sees_survivors(self):
        s = fixture(); put(s, 'Burnside', 'Cincinnati', 3)
        put(s, 'Grant', 'Washington, DC', 1)
        s.spaces['Falmouth'].infantry['CSA'] = 1; s.spaces['Falmouth'].pc = 'CSA'
        #A declared supplied controlled position isolates actual response/CRT
        #and component arithmetic; it is not a complete LOC/history proof.
        def supplied(work, side, place, **kwargs): return True
        p = services(s)
        p.supply = supplied
        p.response_policy = ResponsePolicy(GRAPH, supplied, crossing=p.crossing,
            naval_oracle=p.naval, local_connectivity_complete=True)
        seed_rolls(s, (6,1,1))
        seen = []
        choices = [payload('Burnside', 3, move('Cincinnati', 'Falmouth')),
                   payload('Grant', 1, move('Washington, DC', 'Frederick'))]
        r = play(s, select_sequence(choices, seen), p)
        first = r.details['campaign_ledger']['activations'][0]
        self.assertTrue(first['infantry_updates'])
        self.assertGreater(len(r.details['campaign_ledger']['losses']), 0)
        self.assertLess(s.total_infantry('USA'), 4)
        self.assertEqual(seen[1][0]['spaces']['Falmouth']['infantry']['USA'],
                         s.spaces['Falmouth'].infantry['USA'])
        self.assertTrue(any(x['kind'] == 'battle' for x in
                            r.details['activations'][0]['receipt']['details']['entries']))

    def test_late_unknown_branch_rolls_back_paid_outer_real_interrupt_and_all_state(self):
        s = fixture('CSA', enemy_hand=(1,))
        put(s, 'Lee', 'Manassas', 6, army='Army of Northern Virginia', companions=('Longstreet',))
        first = payload('Lee', 6, move('Manassas', 'Culpepper'),
                        kind='ARMY', army='Army of Northern Virginia')
        seen = []; before = s.canonical_hash()
        with self.assertRaises(RulesBlocked) as error:
            play(s, select_sequence([first, {'kind':'DIVISION'}], seen))
        self.assertEqual(error.exception.subsystem, 'campaign_division')
        self.assertEqual(len(seen), 2)
        self.assertTrue(seen[1][1]['activations'][0]['cancelled'])
        self.assertEqual(s.canonical_hash(), before)
        self.assertEqual(s.hands['USA'], [1]); self.assertEqual(s.hands['CSA'], [85])

    def test_missing_selector_and_missing_actual_response_stop_without_payment(self):
        s = fixture(); choices = two_corps(s); before = s.canonical_hash()
        with self.assertRaises(RulesBlocked) as error:
            play_campaign_land(TurnDriver(s), GRAPH, 'USA', 85, None)
        self.assertEqual(error.exception.subsystem, 'campaign_policy')
        self.assertEqual(s.canonical_hash(), before)
        with self.assertRaises(RulesBlocked) as error:
            play_campaign_land(TurnDriver(s), GRAPH, 'USA', 85, select_sequence(choices))
        self.assertEqual(error.exception.subsystem, 'military_responses')
        self.assertEqual(s.canonical_hash(), before)

    def test_missing_remaining_slot_and_each_unsupported_branch_stay_explicit(self):
        cases = [(None, 'campaign_policy'), ({'kind':'DIVISION'}, 'campaign_division'),
            ({'kind':'NAVAL'}, 'campaign_naval'),
            ({'kind':'ARMY','special_army_naval':True}, 'campaign_special_army_naval'),
            ({'kind':'TELEPORT'}, 'campaign_formation')]
        for raw, subsystem in cases:
            with self.subTest(subsystem=subsystem):
                s = fixture(); choices = two_corps(s); before = s.canonical_hash()
                with self.assertRaises(RulesBlocked) as error:
                    play(s, select_sequence([choices[0], raw]))
                self.assertEqual(error.exception.subsystem, subsystem)
                self.assertEqual(s.canonical_hash(), before)

    def test_selector_gets_only_fresh_own_policy_view_and_can_not_reset_used_ledger(self):
        s = fixture(enemy_hand=(68,)); choices = two_corps(s); seen = []
        def select(view, ledger):
            self.assertNotIn('hands', view); self.assertNotIn('seed', view)
            self.assertNotIn('dice_rng_state', view); self.assertNotIn('general_rng_state', view)
            self.assertNotIn('dispatch_state', view); self.assertNotIn('deck', view)
            self.assertNotIn(68, view['own_hand'])
            self.assertIn('face_up_dispatch', view)
            index = len(ledger['activations'])
            seen.append(index)
            ledger['used_components'].clear()
            view['spaces']['Cincinnati']['infantry']['USA'] = 999
            return choices[index]
        play(s, select)
        self.assertEqual(seen, [0,1])
        self.assertEqual(s.total_infantry('USA'), 2)

    def test_dropped_used_component_stays_used_after_later_unused_force_moves(self):
        s = fixture(); put(s, 'Burnside', 'Cincinnati', 3)
        put(s, 'Grant', 'Washington, DC', 1)
        choices = [payload('Burnside', 3, MilitaryStep('transfer',drop_infantry=1),
                           move('Cincinnati','Falmouth')),
                   payload('Grant', 1, move('Washington, DC','Frederick'))]
        r = play(s, select_sequence(choices))
        ledger = r.details['campaign_ledger']
        at_origin = [t for t,p in ledger['infantry_positions'].items() if p=='Cincinnati']
        self.assertEqual(len(at_origin), 1)
        self.assertIn(at_origin[0], ledger['used_components'])
        self.assertEqual(s.spaces['Falmouth'].infantry['USA'], 2)

    def test_reached_pickup_of_previously_used_sp_is_not_silently_skipped(self):
        s = fixture(); put(s,'Burnside','Cincinnati',1)
        put(s,'Grant','Washington, DC',1)
        choices = [payload('Burnside',1,move('Cincinnati','Falmouth')),
                   payload('Grant',1,move('Washington, DC','Frederick'),
                           move('Frederick','Manassas'),move('Manassas','Fredericksburg'),
                           move('Fredericksburg','Hanover'),move('Hanover','Gordonsville'),
                           move('Gordonsville','Culpepper'),move('Culpepper','Manassas'))]
        #Use an actual adjacent second source instead of fabricating a long
        #route to Kentucky: Butler starts with an unused troop inLexington.
        s.spaces['Washington, DC'].infantry['USA']=0
        s.spaces['Washington, DC'].generals.remove('Grant')
        s.generals['Grant'].update(status='future',space=None,revealed=False)
        put(s,'Butler','Lexington, KY',1)
        choices[1]=payload('Butler',1,move('Lexington, KY','Falmouth'),
                           MilitaryStep('transfer',pickup_infantry=1))
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked) as error:
            play(s,select_sequence(choices))
        self.assertEqual(error.exception.subsystem,'campaign_used_components')
        self.assertEqual(s.canonical_hash(),before)

    def test_outer_context_cannot_supply_a_foreign_component_or_reaction_ledger(self):
        s=fixture(); choices=two_corps(s); before=s.canonical_hash()
        for key in ('reaction_state','campaign_pickup'):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    play(s,select_sequence(choices),context={key:object()})
                self.assertEqual(s.canonical_hash(),before)


if __name__ == '__main__':
    unittest.main()
