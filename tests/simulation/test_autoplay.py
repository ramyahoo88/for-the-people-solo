"""Unattended bot-versus-bot autoplay contracts (docs/AUTOPLAY.md)."""
from copy import deepcopy
import unittest

from src.simulation import autoplay as ap
from src.simulation.administration import campaign_final_counts
from src.simulation.controller import DISPATCHES, initialize_dispatches, policy_view, prepare_normal_dispatch
from src.simulation.graph import MapGraph
from src.simulation.planner import generate_proposals
from src.simulation.runner import attach_known_map_properties
from src.simulation.state import new_1861_state
from src.simulation.turns import TurnDriver
from src.simulation.victory import campaign_final

GRAPH = MapGraph.load()


def opening(seed=3, scenario='1861'):
    state = new_1861_state(seed, scenario)
    attach_known_map_properties(state, GRAPH)
    initialize_dispatches(state)
    TurnDriver(state).deal()
    ap._choose_initiative(state, ap.Deviations(), GRAPH)
    return state


class AutoplayTests(unittest.TestCase):
    def test_one_round_is_planned_executed_and_recorded(self):
        state = opening()
        deviations = ap.Deviations()
        before = state.canonical_hash()
        play = ap.play_normal_round(state, GRAPH, mode='approximate', deviations=deviations)
        self.assertNotEqual(before, state.canonical_hash())
        self.assertEqual(play['side'], 'USA')
        self.assertEqual(state.normal_round['USA'], 1)
        self.assertIn(play['kind'], {'move', 'politics', 'event', 'fort', 'army', 'discard'})
        self.assertIn(play['card'], [entry['card'] for entry in state.logs if entry.get('kind') == 'normal'])

    def test_assessment_never_changes_the_real_state(self):
        state = opening()
        prepare_normal_dispatch(state)
        dispatch = DISPATCHES[state.dispatch_state['USA']['deck']['current']]
        services = ap.AutoServices(state, GRAPH)
        view = policy_view(state, 'USA')
        before = state.canonical_hash()
        moves = [p for p in generate_proposals(view, GRAPH, dispatch, services) if p.kind == 'move'][:150]
        self.assertTrue(moves)
        for proposal in moves:
            services.assess(view, dispatch, proposal)
        self.assertEqual(before, state.canonical_hash())

    def test_deep_unsupplied_endpoint_is_rejected_by_screen_f4(self):
        state = opening()
        prepare_normal_dispatch(state)
        dispatch = DISPATCHES[state.dispatch_state['USA']['deck']['current']]
        services = ap.AutoServices(state, GRAPH)
        view = policy_view(state, 'USA')
        deep = [p for p in generate_proposals(view, GRAPH, dispatch, services)
                if p.kind == 'move' and p.target == 'Wilmington, NC']
        self.assertTrue(deep)
        verdicts = {services.assess(view, dispatch, p).reason for p in deep}
        self.assertTrue(any('F.4' in v for v in verdicts), verdicts)

    def test_strict_mode_reports_rather_than_substitutes(self):
        result = ap.run_game(3, mode='strict', graph=GRAPH, max_steps=4)
        self.assertFalse(result['completed'])
        self.assertIsNone(result['winner'])
        self.assertIn(result['classification'], {'unsupported_rule', 'truncated'})

    def test_truncated_game_is_never_counted_as_a_result(self):
        result = ap.run_game(3, mode='approximate', graph=GRAPH, max_steps=3)
        self.assertEqual(result['classification'], 'truncated')
        self.assertFalse(result['completed'])
        self.assertIsNone(result['winner'])
        self.assertEqual(result['normal_plays'], len(result['plays']))

    def test_defender_commander_tie_uses_dispatch_name_order(self):
        state = opening()
        usa = sorted(g for g, row in state.generals.items()
                     if row['side'] == 'USA' and not row['cavalry'] and row.get('status') == 'map')[:2]
        self.assertEqual(len(usa), 2)
        space = 'Harrisburg'
        for g in usa:
            old = state.generals[g]['space']
            state.spaces[old].generals.remove(g)
            state.spaces[space].generals.append(g)
            state.generals[g]['space'] = space
            state.generals[g]['political'] = 7
        current = state.dispatch_state['USA']['deck']['current']
        descending = DISPATCHES[current]['tie_direction'] == 'descending'
        expected = sorted(usa, key=str.casefold, reverse=descending)[0]
        self.assertEqual(ap.AutoServices.defender_commander(state, 'USA', space), expected)


class CampaignFinalTests(unittest.TestCase):
    def test_17_3_counts_controlled_and_cancelled_states(self):
        state = new_1861_state(1, 'campaign')
        for name in ('Missouri', 'Kentucky', 'West Virginia', 'Tennessee', 'Virginia', 'Georgia',
                     'Alabama', 'Mississippi', 'Louisiana', 'Arkansas'):
            state.state_control[name] = 'USA'
        self.assertEqual(campaign_final_counts(state)['controlled_states'], 10)
        self.assertEqual(campaign_final_counts(state)['cancelled_states'], 0)
        ohio = [n for n, s in state.spaces.items() if s.state == 'Ohio'][:3]
        for n in ohio:
            state.spaces[n].pc = 'CSA'
        counts = campaign_final_counts(state)
        self.assertEqual(counts['cancelled_states'], 1)
        self.assertEqual(campaign_final(**counts, union_sw=100, confederate_sw=100).winner, 'CSA')
        self.assertEqual(campaign_final(**counts, union_sw=126, confederate_sw=100).winner, 'USA')

    def test_returned_cavalry_sp_is_placed_not_blocked(self):
        for side in ('USA', 'CSA'):
            state = new_1861_state(1, 'campaign')
            attach_known_map_properties(state, GRAPH)
            initialize_dispatches(state)
            state.turn, state.phase = 2, f'reinforcement_A_{side}'
            state.cavalry_sp_return_track = [{'side': side, 'return_turn': 2, 'general': 'X',
                                              'cause': '5.54 cavalry-general casualty', 'sp': 1}]
            deviations = ap.Deviations()
            services = ap.AutoServices(state, GRAPH, mode='approximate', deviations=deviations)
            driver = TurnDriver(state)
            before = state.total_infantry(side)
            with ap._Approximations(deviations, True):
                ap._register_phases(services, driver, deviations)
                receipt = driver.advance_phase()
            rows = receipt.details['returned_cavalry_sp']
            self.assertEqual(len(rows), 1)
            self.assertIsNotNone(rows[0]['space'])
            self.assertEqual(state.cavalry_sp_return_track, [])
            arrivals = sum(p.get('infantry', 0) for p in receipt.details.get('placements', ()))
            self.assertEqual(state.total_infantry(side), before + arrivals + 1)
            if side == 'CSA':
                space = rows[0]['space']
                self.assertEqual(state.control_of(space), 'CSA')

    def test_floor_screen_matches_5_29_and_5_34(self):
        def space(inf=0, cav=(), gens=(), army=None, fort=None):
            return {'infantry': {'USA': inf, 'CSA': 0}, 'cavalry': list(cav), 'generals': list(gens),
                    'army': army, 'fort': fort, 'coastal_fort': False}
        view = {'spaces': {'A': space(2, gens=('g1', 'g2')), 'B': space(1, gens=('g3', 'g4'))},
                'cavalry': {}, 'generals': {g: {'side': 'USA'} for g in ('g1', 'g2', 'g3', 'g4')},
                'armies': {}}
        corps = {'kind': 'CORPS', 'army': None, 'infantry': 1, 'cavalry': (), 'generals': ('g1',)}
        # g2 keeps one SP at A; B would hold three generals with two SP (limit SP+1 = 3): legal.
        self.assertIsNone(ap._floor_violation(view, 'USA', corps, 'A', 'B'))
        # Taking both SP strands g2 at A (5.34).
        self.assertIn('5.34', ap._floor_violation(view, 'USA', {**corps, 'infantry': 2}, 'A', 'B'))
        # Two generals with one SP into B: four generals, two SP (endpoint limit).
        both = {**corps, 'generals': ('g1', 'g2'), 'infantry': 1}
        view['spaces']['A']['infantry']['USA'] = 1
        self.assertIn('Endpoint', ap._floor_violation(view, 'USA', both, 'A', 'B'))


if __name__ == '__main__':
    unittest.main()
