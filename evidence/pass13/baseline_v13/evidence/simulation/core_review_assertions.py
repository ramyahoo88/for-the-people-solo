"""Independent kernel acceptance assertions; no completed-game claim.

The synthetic handlers below exercise transaction boundaries only. Returning an
EffectReceipt in a unit fixture does not certify any real operation or game.
"""
from copy import deepcopy
from hashlib import sha256
from io import StringIO
from pathlib import Path
import argparse
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.simulation.state import new_1861_state, WorldState, RulesBlocked
from src.simulation.turns import TurnDriver, CardAuthorization, EffectReceipt, hand_size, reinforcement_schedule
from src.simulation.victory import score_1861, campaign_checkpoint, campaign_final, ScoringAmbiguity
from src.simulation.graph import MapGraph, GraphNotReady


def hands(state, usa, csa):
    chosen = list(usa) + list(csa)
    if len(chosen) != len(set(chosen)):
        raise ValueError('Synthetic fixture must conserve real unique identities')
    state.deck.draw_pile = [n for n in state.deck.draw_pile if n not in chosen]
    state.deck.hands = {'USA': list(usa), 'CSA': list(csa)}
    state.phase = 'strategy'; state.current_side = 'USA'
    state.validate()


class IndependentKernelContracts(unittest.TestCase):
    def test_official_full_initial_sp_and_piece_vector(self):
        s = new_1861_state(551)
        usa = {'Washington, DC': 5, 'Springfield, IL': 1, 'Cairo': 1,
               'Indianapolis': 1, 'Frederick': 1, 'St. Louis': 2,
               'Cincinnati': 1, 'Columbus, OH': 1, 'Pittsburgh': 2,
               'Philadelphia': 1, 'Harpers Ferry': 2, 'Fort Monroe': 1}
        csa = {'Fayetteville, AR': 1, 'Little Rock': 1, 'Mobile': 1,
               'Columbus, KY': 1, 'Fort Sumter': 1, 'Dover, TN': 1,
               'Memphis': 1, 'Nashville': 1, 'Winchester, VA': 1,
               'Manassas': 3, 'Richmond': 1}
        for side, expected in [('USA', usa), ('CSA', csa)]:
            observed = {n: x.infantry[side] for n, x in s.spaces.items() if x.infantry[side]}
            self.assertEqual(observed, expected)
        self.assertEqual((len(s.spaces), s.total_infantry('USA'), s.total_infantry('CSA')), (244, 19, 13))
        self.assertEqual(s.capitals, {'USA': 'Washington, DC', 'CSA': 'Richmond'})
        self.assertEqual(s.sw, {'USA': {'value': 100, 'direction': '-'}, 'CSA': {'value': 100, 'direction': '+'}})
        self.assertEqual(s.armies['Army of the Potomac']['commander'], 'McDowell')
        self.assertEqual({n: x.fort for n, x in s.spaces.items() if x.fort},
                         {'Washington, DC': 'USA', 'Columbus, KY': 'CSA', 'Dover, TN': 'CSA', 'Richmond': 'CSA'})
        self.assertEqual((s.control_of('St. Louis'), s.control_of('Columbus, KY'), s.control_of('New Madrid')),
                         ('USA', 'CSA', 'CSA'))
        self.assertIsNone(s.control_of('Falmouth'))

    def test_real_turn_deal_counts_and_conservation(self):
        for turn, expected in [(1, 4), (2, 5), (3, 6), (4, 7), (13, 7)]:
            s = new_1861_state(811, 'campaign'); s.turn = turn
            d = TurnDriver(s); d.deal()
            self.assertEqual((len(s.hands['USA']), len(s.hands['CSA']), len(s.deck.draw_pile)),
                             (expected, expected, 130 - 2 * expected))
            s.deck.validate()
        self.assertEqual([hand_size(t) for t in range(1, 5)], [4, 5, 6, 7])

    def test_actual_reinforcement_schedule(self):
        self.assertEqual(reinforcement_schedule(1), ())
        self.assertEqual(reinforcement_schedule(2),
            ('reinforcement_A_USA', 'reinforcement_A_CSA', 'reinforcement_B_USA',
             'reinforcement_B_CSA', 'reinforcement_C_USA', 'reinforcement_C_CSA', 'general_reveal'))
        self.assertEqual(reinforcement_schedule(3),
            ('reinforcement_B_USA', 'reinforcement_B_CSA', 'reinforcement_C_USA',
             'reinforcement_C_CSA', 'general_reveal'))

    def test_saved_full_state_preserves_rng_next_card(self):
        s = new_1861_state(811); TurnDriver(s).deal()
        saved = WorldState.from_dict(json.loads(json.dumps(s.to_dict())))
        self.assertEqual(saved.canonical_hash(), s.canonical_hash())
        self.assertEqual(saved.deck.draw_one('USA'), s.deck.draw_one('USA'))
        self.assertEqual(saved.canonical_hash(), s.canonical_hash())

    def test_unimplemented_action_does_not_spend_real_card(self):
        s = new_1861_state(5); hands(s, [12, 15], [17])
        before = s.canonical_hash()
        with self.assertRaises(RulesBlocked):
            TurnDriver(s).play_normal('USA', 12, 'OC')
        self.assertEqual(s.canonical_hash(), before)

    def test_effect_failure_rolls_back_rng_sp_sw_card_and_log(self):
        s = new_1861_state(5); hands(s, [12, 15], [17])
        before = s.canonical_hash()
        def broken(work):
            work.deck.draw_one('CSA')
            work.spaces['Cairo'].infantry['USA'] += 3
            work.sw['USA']['value'] += 11
            work.logs.append({'kind': 'synthetic-failing-handler'})
            raise RulesBlocked('Independent transaction rollback witness', subsystem='review_fixture')
        with self.assertRaises(RulesBlocked):
            TurnDriver(s).play_normal('USA', 12, 'OC', broken)
        self.assertEqual(s.canonical_hash(), before)

    def test_actual_nested_response_payment_and_printed_draw(self):
        s = new_1861_state(5); hands(s, [130, 15], [12, 17])
        s.current_side = 'CSA'
        initial_draw_count = len(s.deck.draw_pile)
        def synthetic_normal(work):
            def synthetic_response(_work):
                return EffectReceipt('synthetic-response-accounting-only', ('3.32', 'card130'))
            TurnDriver(work).play_response('USA', 130, synthetic_response,
                authorization=CardAuthorization(event_legal=True, remove_on_event=True,
                    response_window_legal=True, printed_replacement_draws=1))
            return EffectReceipt('synthetic-normal-accounting-only', ('3.32',))
        TurnDriver(s).play_normal('CSA', 12, 'OC', synthetic_normal)
        self.assertEqual(s.current_side, 'USA')
        self.assertEqual(s.normal_round, {'USA': 0, 'CSA': 1})
        self.assertEqual(len(s.hands['USA']), 2)
        self.assertEqual(s.hands['CSA'], [17])
        self.assertIn(130, s.deck.removed); self.assertIn(12, s.deck.discard)
        self.assertEqual(len(s.deck.draw_pile), initial_draw_count - 1)
        self.assertEqual(s.deck.resolving, [])
        s.deck.validate()

    def test_public_views_ignore_hidden_hand_and_future_randomness(self):
        s = new_1861_state(5); hands(s, [12, 15], [17, 18])
        other = s.clone()
        replacement = other.deck.draw_pile.pop()
        returned = other.deck.hands['CSA'].pop()
        other.deck.draw_pile.append(returned)
        other.deck.hands['CSA'].append(replacement)
        other.logs.append({'future_private_note': 'must not be policy input'})
        other.general_rng_state = new_1861_state(991).general_rng_state
        other.dice_rng_state = new_1861_state(992).dice_rng_state
        other.validate()
        self.assertEqual(s.public_view('USA'), other.public_view('USA'))
        self.assertFalse({'deck', 'hands', 'logs', 'general_rng_state', 'dice_rng_state'}.intersection(s.public_view('USA')))

    def test_qualified_forced_special_does_not_silently_discard(self):
        s = new_1861_state(5); hands(s, [81, 15], [17])
        before = s.canonical_hash()
        with self.assertRaises(RulesBlocked):
            s.deck.force_discard('USA', 81, special_qualified=True)
        self.assertEqual(s.canonical_hash(), before)
        s.deck.force_discard('USA', 81, special_qualified=False)
        self.assertTrue(s.deck.reshuffle_before_next_turn)
        self.assertIn(81, s.deck.discard)
        s.deck.validate()

    def test_unscored_terminal_claim_is_rejected_and_phase_atomic(self):
        s = new_1861_state(17); s.phase = 'capital_relocation'
        before = s.canonical_hash()
        def missing_score(work):
            work.game_over = True
            return EffectReceipt('synthetic-invalid-terminal-claim', ('3.41',))
        d = TurnDriver(s); d.register_phase('capital_relocation', missing_score)
        with self.assertRaises((ValueError, RulesBlocked)):
            d.advance_phase()
        self.assertEqual(s.canonical_hash(), before)

    def test_stable_zero_sp_army_is_rejected(self):
        s = new_1861_state(17)
        s.spaces['Washington, DC'].infantry['USA'] = 0
        with self.assertRaises(ValueError):
            s.validate()

    def test_army_location_may_hold_excess_infantry(self):
        #5.24 explicitly leaves excess in the space after consolidating15SP
        #into the remaining Army. The location itself has no stacking cap5.11.
        s = new_1861_state(17)
        s.spaces['Washington, DC'].infantry['USA'] = 16
        s.validate()
        self.assertEqual(s.spaces['Washington, DC'].infantry['USA'], 16)

    def test_army_space_links_must_agree(self):
        s = new_1861_state(17)
        s.armies['Army of the Potomac']['space'] = 'Richmond'
        with self.assertRaises(ValueError):
            s.validate()

    def test_1861_thresholds_draw_and_simultaneous_conditions(self):
        neutral = {'Missouri': None, 'Kentucky': None, 'West Virginia': None}
        self.assertEqual(score_1861(neutral, 85, 80).result, 'draw')
        self.assertEqual(score_1861(neutral, 85, 79).winner, 'USA')
        self.assertEqual(score_1861(neutral, 84, 80).winner, 'CSA')
        with self.assertRaises(ScoringAmbiguity):
            score_1861(neutral, 84, 79)
        all_union = {k: 'USA' for k in neutral}
        self.assertEqual(score_1861(all_union, 100, 100).winner, 'USA')
        csa = dict(neutral, Missouri='CSA', Kentucky='CSA')
        self.assertEqual(score_1861(csa, 100, 100).winner, 'CSA')

    def test_campaign_checkpoints_and_strict_thresholds(self):
        self.assertEqual(campaign_checkpoint(0, 0, turn=3, checkpoint='pc_step').winner, 'USA')
        self.assertEqual(campaign_checkpoint(51, 102, turn=3, checkpoint='turn_end').result, 'ongoing')
        self.assertEqual(campaign_checkpoint(51, 103, turn=3, checkpoint='instant').result, 'ongoing')
        self.assertEqual(campaign_checkpoint(51, 103, turn=3, checkpoint='turn_end').winner, 'CSA')
        self.assertEqual(campaign_checkpoint(49, 90, turn=11, checkpoint='turn_end').result, 'ongoing')
        self.assertEqual(campaign_checkpoint(50, 90, turn=12, checkpoint='turn_end').result, 'ongoing')
        self.assertEqual(campaign_checkpoint(49, 90, turn=12, checkpoint='turn_end').winner, 'CSA')

    def test_final_campaign_positive_sw_equivalents_and_cancellations(self):
        self.assertEqual(campaign_final(controlled_states=9, cancelled_states=1, union_sw=101, confederate_sw=50).winner, 'USA')
        self.assertEqual(campaign_final(controlled_states=9, cancelled_states=1, union_sw=99, confederate_sw=50).winner, 'CSA')
        self.assertEqual(campaign_final(controlled_states=10, cancelled_states=0, union_sw=10, confederate_sw=100).winner, 'USA')
        self.assertEqual(campaign_final(controlled_states=10, cancelled_states=1, union_sw=10, confederate_sw=100).winner, 'CSA')

    def test_structural_graph_is_not_legal_route_certification(self):
        graph = MapGraph([{'name': 'A', 'state': 'fixture'}, {'name': 'B', 'state': 'fixture'}],
            [{'region': 'fixture', 'nodes': [], 'edges': [{'a': 'A', 'b': 'B',
              'modes': ['rail'], 'reviewed': True, 'available_from_turn': 1}]}])
        route = graph.structural_paths('A', 'B')[0]
        self.assertFalse(route.legal_movement_certified)
        with self.assertRaises(GraphNotReady):
            graph.require_legal_route('A', 'B')
        with self.assertRaises(GraphNotReady):
            MapGraph.available({'a': 'A', 'b': 'B', 'modes': ['rail'], 'available_from_turn': None}, 'rail', 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--receipt', default='evidence/simulation/core_review_results.json')
    args = parser.parse_args()
    stream = StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(IndependentKernelContracts))
    paths = ['src/simulation/state.py', 'src/simulation/turns.py', 'src/simulation/graph.py',
             'src/simulation/victory.py', 'evidence/simulation/core_review_assertions.py']
    receipt = {'scope': 'Independent source-derived kernel boundaries and synthetic transaction tests; no complete game, full operation or full legal generator',
               'tests_run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
               'results': stream.getvalue(),
               'source_sha256': {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in paths},
               'sources': ['Official2024 2/3/4/5.21/10/13.2/17.21/17.3', 'PrintedCRT and fullmovement not exercised here'],
               'completed_games': 0, 'full_campaigns': 0, 'physical_trials': 0}
    destination = ROOT / args.receipt
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(receipt, indent=2) + '\n')
    print(stream.getvalue())
    return 0 if result.wasSuccessful() else 1

if __name__ == '__main__':
    sys.exit(main())
