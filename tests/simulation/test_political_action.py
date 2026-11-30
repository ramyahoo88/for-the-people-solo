"""Actual normal OC payments and target-only source-consequence contracts.

Positions include source-grounded action fixtures and invalid/unsupported
adversarial inputs, not replayed preceding moves, whole turns or games. Actual
map/supply witnesses are identified separately.
"""
import unittest
from dataclasses import replace
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.turns import TurnDriver
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver, SupplyResult
from src.simulation.political_action import (prepare_political_oc,
    play_prepared_political_oc, play_political_oc)


def fixture(usa=(15, 1, 12, 67), csa=(9, 10, 18, 32), *, scenario='1861'):
    state = new_1861_state(712, scenario=scenario)
    dealt = set(usa) | set(csa)
    assert len(dealt) == len(usa) + len(csa)
    state.deck.draw_pile = [n for n in state.deck.draw_pile if n not in dealt]
    state.deck.hands = {'USA': list(usa), 'CSA': list(csa)}
    state.deck.draws = len(dealt)
    state.phase = 'initiative'
    driver = TurnDriver(state)
    driver.choose_first('USA')
    return state, driver


def occupy(state, name, origin='Columbus, OH', side='USA'):
    state.spaces[origin].infantry[side] -= 1
    state.spaces[name].infantry[side] += 1


def actual_loc(graph):
    return lambda work, side, name: SupplyResolver(work, graph).loc(side, name)


def corridor_to_atlanta(state):
    # Actual rail/road connections from Cincinnati to the constructed occupation.
    for n in ['Falmouth', 'Lexington, KY', 'Somerset', 'Clinton', 'Knoxville',
              'Cleveland, TN', 'Dalton', 'Kingston, GA']:
        state.spaces[n].pc = 'USA'


class PoliticalActionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = MapGraph.load()

    def assert_atomic(self, state, call, exception=(ValueError, RulesBlocked)):
        before = state.canonical_hash()
        with self.assertRaises(exception):
            call()
        self.assertEqual(state.canonical_hash(), before)

    def test_real_fisher_one_oc_after_landing_and_target_only_effect(self):
        s, d = fixture()
        occupy(s, 'Fort Fisher')
        occupy(s, 'Fort Pulaski', origin='Pittsburgh')
        s.sw = {'USA': {'value': 98, 'direction': '-'}, 'CSA': {'value': 100, 'direction': '+'}}
        total = s.total_infantry('USA'); pile = s.deck.draw_pile[:]
        r = play_political_oc(d, 'USA', 15, ['Fort Fisher'], actual_loc(self.graph))
        self.assertEqual(s.spaces['Fort Fisher'].control, 'USA')
        self.assertEqual(s.spaces['Fort Pulaski'].control, 'CSA')
        self.assertEqual(s.sw, {'USA': {'value': 101, 'direction': '+'}, 'CSA': {'value': 96, 'direction': '-'}})
        self.assertEqual(s.hands['USA'], [1, 12, 67]); self.assertEqual(s.deck.discard, [15])
        self.assertEqual(s.current_side, 'CSA'); self.assertEqual(s.normal_round['USA'], 1)
        self.assertEqual(s.total_infantry('USA'), total); self.assertEqual(s.deck.draw_pile, pile)
        self.assertEqual(r.details['targets'], ['Fort Fisher']); self.assertEqual(r.details['coastal_captures'], ['Fort Fisher'])
        self.assertFalse(r.details['supply_checks'][0]['result']['evidence']['coastal_OOS_immunity_used_as_LOC'])

    def test_three_oc_neutral_border_placements_do_not_need_infantry_or_loc(self):
        s, d = fixture()
        def forbidden(*_):
            raise AssertionError('Neutral Border exception requires no infantry LOC')
        r = play_political_oc(d, 'USA', 12, ['Falmouth', 'Lexington, KY', 'Frankfort'], forbidden)
        self.assertTrue(all(s.control_of(n) == 'USA' for n in ['Falmouth', 'Lexington, KY', 'Frankfort']))
        self.assertEqual(s.deck.discard, [12]); self.assertEqual(len(r.details['conversions']), 3)
        self.assertEqual(r.details['supply_checks'], []); self.assertEqual(s.strategy_round, 1)
        self.assertEqual(s.sw['USA']['value'], 100)

    def test_three_oc_uses_live_sequential_loc_chain(self):
        s, d = fixture()
        for name, origin in [('Falmouth', 'Pittsburgh'), ('Lexington, KY', 'Pittsburgh'), ('Frankfort', 'Columbus, OH')]:
            occupy(s, name, origin=origin); s.spaces[name].pc = 'CSA'
        s.spaces['Louisville'].pc = 'CSA'  # Close the alternative neutral southern approach.
        self.assertEqual(SupplyResolver(s, self.graph).loc('USA', 'Lexington, KY').status, 'unknown')
        observed = []
        def loc(work, side, name):
            result = SupplyResolver(work, self.graph).loc(side, name)
            observed.append((name, work.control_of('Falmouth'), work.control_of('Lexington, KY'), result.status))
            return result
        play_political_oc(d, 'USA', 12, ['Falmouth', 'Lexington, KY', 'Frankfort'], loc)
        self.assertEqual([x[0] for x in observed], ['Falmouth', 'Lexington, KY', 'Frankfort'])
        self.assertEqual(observed[1][1], 'USA'); self.assertEqual(observed[2][2], 'USA')
        self.assertTrue(all(x[3] == 'supplied' for x in observed))
        self.assertEqual(s.deck.discard, [12]); self.assertEqual(s.normal_round['USA'], 1)

    def test_later_unknown_rolls_back_prior_conversions_and_payment(self):
        s, d = fixture()
        for name, origin in [('Falmouth', 'Pittsburgh'), ('Lexington, KY', 'Pittsburgh'), ('Frankfort', 'Columbus, OH')]:
            occupy(s, name, origin=origin); s.spaces[name].pc = 'CSA'
        def loc(work, side, name):
            if name == 'Frankfort':
                return SupplyResult('unknown', (), None, 'Explicitly unresolved final target')
            return SupplyResolver(work, self.graph).loc(side, name)
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 12, ['Falmouth', 'Lexington, KY', 'Frankfort'], loc))
        self.assertEqual(s.spaces['Falmouth'].pc, 'CSA'); self.assertIn(12, s.hands['USA'])

    def test_actual_resource_value_and_fortune_once(self):
        s, d = fixture()
        occupy(s, 'Atlanta'); corridor_to_atlanta(s)
        r = play_political_oc(d, 'USA', 15, ['Atlanta'], actual_loc(self.graph))
        self.assertTrue(s.spaces['Atlanta'].resource_destroyed)
        self.assertEqual(r.details['resources_destroyed'], [{'space': 'Atlanta', 'value': 5}])
        self.assertEqual(s.sw, {'USA': {'value': 107, 'direction': '+'}, 'CSA': {'value': 92, 'direction': '-'}})
        # Separate constructed post-recapture position; no earlier battle is modeled.
        s.spaces['Atlanta'].pc = None; s.current_side = 'USA'; old = dict(s.sw['USA'])
        r = play_political_oc(d, 'USA', 1, ['Atlanta'], actual_loc(self.graph))
        self.assertEqual(r.details['resources_destroyed'], []); self.assertEqual(s.sw['USA'], old)
        self.assertEqual(s.destroyed_resources.count('Atlanta'), 1)

    def test_unoccupied_associated_fort_flips_with_actual_port_and_sw(self):
        s, d = fixture(); occupy(s, 'Savannah')
        corridor_to_atlanta(s)
        for n in ['Atlanta', 'Union Pt.', 'Camack', 'Warrenton', 'Augusta', 'Millen']:
            space = s.spaces[n]; space.pc = 'USA'
            space.resource_value = self.graph.nodes[n]['properties']['resource_value']
            if space.resource_value:
                space.resource_destroyed = True; s.destroyed_resources.append(n)
        # Real land LOC reaches north; a still-guarded enemy-PC Savannah is NOT
        # invented as its own sea supply source.
        r = play_political_oc(d, 'USA', 15, ['Savannah'], actual_loc(self.graph),
            resource_values=lambda work, name: self.graph.nodes[name]['properties']['resource_value'])
        self.assertEqual(s.control_of('Savannah'), 'USA'); self.assertEqual(s.control_of('Fort Pulaski'), 'USA')
        self.assertEqual(r.details['coastal_captures'], ['Fort Pulaski'])
        self.assertEqual(s.sw['USA']['value'], 103); self.assertEqual(s.sw['CSA']['value'], 96)

    def test_actual_known_naval_weapons_removed_on_pc(self):
        s, d = fixture(); occupy(s, 'Fort Fisher')
        s.spaces['Fort Fisher'].naval_weapons = {'torpedoes': 'CSA', 'Hunley': 'CSA'}
        r = play_political_oc(d, 'USA', 15, ['Fort Fisher'], actual_loc(self.graph))
        self.assertEqual(s.spaces['Fort Fisher'].naval_weapons, {})
        self.assertEqual(len(r.details['weapons_removed']), 2)
        self.assertEqual(s.sw['USA']['value'], 103)  # No invented weapon SW.

    def test_capital_flight_forbids_pc(self):
        s, d = fixture(); s.capitals['USA'] = None
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, ['Falmouth']))

    def test_enemy_occupied_or_nonborder_unoccupied_targets_rejected(self):
        s, d = fixture()
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, ['Manassas']))
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, ['Atlanta']))

    def test_cavalry_alone_is_not_infantry_for_enemy_pc(self):
        s, d = fixture(); space = s.spaces['Falmouth']; space.pc = 'CSA'
        s.spaces['Columbus, OH'].infantry['USA'] -= 1
        space.generals.append('Stoneman'); space.cavalry.append('Stoneman')
        s.generals['Stoneman'].update(status='map', space='Falmouth', revealed=True)
        s.cavalry['Stoneman'] = {'general': 'Stoneman', 'side': 'USA', 'space': 'Falmouth', 'sp': 1}
        s.validate()
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, ['Falmouth'], actual_loc(self.graph)))

    def test_partial_ops_unknown_not_declared_illegal_and_overpayment_rejected(self):
        s, d = fixture()
        before = s.canonical_hash()
        with self.assertRaises(RulesBlocked) as error:
            play_political_oc(d, 'USA', 12, ['Falmouth'])
        self.assertEqual(error.exception.subsystem, 'partial_pc_spending')
        self.assertEqual(s.canonical_hash(), before)
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, ['Falmouth', 'Frankfort']))
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 12, ['Falmouth', 'Falmouth', 'Frankfort']))
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, []))

    def test_unordered_target_collections_are_rejected_atomically(self):
        s, d = fixture()
        for targets in [{'Falmouth', 'Lexington, KY', 'Somerset'},
                        {'Falmouth': 1, 'Lexington, KY': 1, 'Somerset': 1}]:
            self.assert_atomic(s, lambda targets=targets: play_political_oc(d, 'USA', 12, targets))

    def test_stale_or_tampered_preparation_is_atomic(self):
        s, d = fixture(); plan = prepare_political_oc(s, 'USA', 15, ['Falmouth'])
        s.sw['USA']['value'] = 99
        self.assert_atomic(s, lambda: play_prepared_political_oc(d, plan, None))
        plan = prepare_political_oc(s, 'USA', 15, ['Falmouth'])
        self.assert_atomic(s, lambda: play_prepared_political_oc(d, replace(plan, ops=3), None))

    def test_red_river_oc_applies_its_grand_ecore_test_and_counterfort_stays_atomic(self):
        # #14 is an ordinary Union OC; the driver then applies its end test:
        # -5 Union SW with no Union SP on or next to Grand Ecore, and removal.
        s, d = fixture(usa=(14, 15, 12, 67))
        sw = s.sw['USA']['value']
        receipt = play_political_oc(d, 'USA', 14, ['Falmouth', 'Lexington, KY', 'Frankfort'])
        self.assertFalse(receipt.details['red_river']['union_sp_on_or_adjacent'])
        self.assertLess(s.sw['USA']['value'], sw)
        self.assertIn(14, s.deck.removed)
        s, d = fixture(usa=(14, 15, 12, 67))
        occupy(s, 'Dover, TN')
        # Deliberately stale post-battle counter-fort state must not be repaired for free.
        s.spaces['Dover, TN'].infantry['CSA'] = 0
        s.spaces['Richmond'].infantry['CSA'] += 1
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, ['Dover, TN'], actual_loc(self.graph)))

    def test_unknown_resource_or_supply_is_atomic(self):
        s, d = fixture(); occupy(s, 'Atlanta'); corridor_to_atlanta(s)
        s.spaces['Atlanta'].resource_value = None
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, ['Atlanta'], actual_loc(self.graph)))
        s.spaces['Atlanta'].resource_value = 5
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, ['Atlanta'], lambda *_: SupplyResult('unknown', (), None, 'Not certified')))
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, ['Atlanta'], lambda *_: True))

    def test_impure_supply_callback_and_unknown_weapon_are_atomic(self):
        s, d = fixture(); occupy(s, 'Fort Fisher')
        def impure(work, *_):
            work.blockade += 1
            return SupplyResult('supplied', ('Fort Fisher',), 'Fort Fisher', 'Bad mutating callback')
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, ['Fort Fisher'], impure))
        s.spaces['Fort Fisher'].naval_weapons = {'unknown-superweapon': 'CSA'}
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, ['Fort Fisher'], actual_loc(self.graph)))

    def test_csa_cannot_regain_a_coastal_fort_by_politics(self):
        # 6.82: only Fort Monroe (by land) or Galveston (#115) returns a coastal fort.
        s, d = fixture(csa=(5, 10, 18, 32)); s.current_side = 'CSA'
        s.spaces['Fort Pickens'].infantry['CSA'] = 1
        before = s.canonical_hash()
        with self.assertRaises(ValueError):
            play_political_oc(d, 'CSA', 5, ['Fort Pickens'])
        self.assertEqual(s.canonical_hash(), before)

    def test_wrong_actor_and_mandatory_ep_cannot_be_bypassed(self):
        s, d = fixture()
        self.assert_atomic(s, lambda: play_political_oc(d, 'CSA', 9, ['Falmouth']))
        s, d = fixture(usa=(15, 81, 12, 67)); s.ep_qualified_while_held = True
        self.assert_atomic(s, lambda: play_political_oc(d, 'USA', 15, ['Falmouth']))

    def test_known_final_target_campaign_ending_uses_actual_card_and_checkpoint(self):
        s, d = fixture(scenario='campaign'); occupy(s, 'Fort Fisher')
        s.sw['CSA'] = {'value': 1, 'direction': '-'}
        play_political_oc(d, 'USA', 15, ['Fort Fisher'], actual_loc(self.graph))
        self.assertTrue(s.game_over); self.assertEqual(s.phase, 'game_over')
        self.assertEqual((s.result['winner'], s.result['rule'], s.result['checkpoint']), ('USA', '17.21', 'after_effect'))
        self.assertEqual(s.deck.discard, [15]); self.assertEqual(s.sw['CSA']['value'], 0)
        self.assertIn('normal OC political operation', s.result['reason'])
        self.assertIsNone(s.current_side)

    def test_mid_operation_instant_ending_does_not_apply_later_targets(self):
        s, d = fixture(scenario='campaign'); occupy(s, 'Atlanta'); corridor_to_atlanta(s)
        s.sw['CSA'] = {'value': 5, 'direction': '-'}
        # No false completion: actual instant17.21 prefix needs a dedicated adapter.
        before = s.canonical_hash()
        with self.assertRaises(RulesBlocked) as error:
            play_political_oc(d, 'USA', 12, ['Atlanta', 'Falmouth', 'Frankfort'], actual_loc(self.graph))
        self.assertEqual(error.exception.subsystem, 'mid_operation_victory')
        self.assertEqual(s.canonical_hash(), before)

    def test_mid_derived_coastal_capture_ending_is_also_atomic(self):
        s, d = fixture(scenario='campaign'); occupy(s, 'Columbus, GA')
        s.sw['CSA'] = {'value': 3, 'direction': '-'}
        corridor_to_atlanta(s)
        for n in ['Opelika', 'Newnan', 'Atlanta']:
            space = s.spaces[n]; space.pc = 'USA'
            space.resource_value = self.graph.nodes[n]['properties']['resource_value']
            if space.resource_value:
                space.resource_destroyed = True; s.destroyed_resources.append(n)
        before = s.canonical_hash()
        with self.assertRaises(RulesBlocked) as error:
            play_political_oc(d, 'USA', 15, ['Columbus, GA'], actual_loc(self.graph))
        self.assertEqual(error.exception.subsystem, 'mid_operation_victory')
        self.assertEqual(s.canonical_hash(), before)


if __name__ == '__main__':
    unittest.main()
