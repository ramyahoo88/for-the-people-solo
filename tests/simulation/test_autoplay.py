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
        self.assertIn(play['kind'], {'move', 'politics', 'event', 'fort', 'army', 'discard', 'naval',
                                     'relief', 'reorganization'})
        self.assertIn(play['card'], [entry['card'] for entry in state.logs if entry.get('kind') == 'normal'])

    def test_spent_retry_budget_falls_back_to_a_discard(self):
        state = opening()
        deviations = ap.Deviations()
        play = ap.play_normal_round(state, GRAPH, mode='approximate', deviations=deviations, max_retries=0)
        self.assertEqual(play['kind'], 'discard')
        self.assertIn('retry_budget_discard', deviations.summary())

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


class FunctionSelectorTests(unittest.TestCase):
    """Naval, relief, reorganization and strategic-movement choices (autoplay 0.2)."""

    def setUp(self):
        self.state = opening()
        prepare_normal_dispatch(self.state)
        self.dispatch = DISPATCHES[self.state.dispatch_state['USA']['deck']['current']]
        self.services = ap.AutoServices(self.state, GRAPH)
        self.view = policy_view(self.state, 'USA')

    def test_transfer_relief_goes_to_an_army_the_relieved_general_commands_better(self):
        from src.simulation.autoplay_functions import _transfer_target
        s = self.state
        a = s.armies['Army of the Potomac']
        s.armies['Army of the West'] = {'side': 'USA', 'space': 'Baltimore', 'commander': 'Fremont',
                                        'subordinates': [], 'cavalry': [], 'elite': 0}
        s.spaces['Baltimore'].infantry['USA'] = 8
        s.generals['Fremont'].update(strategy=3, offense=0, political=2)
        s.generals[a['commander']].update(strategy=1, offense=1)
        self.assertEqual(_transfer_target(s, 'USA', 'Army of the Potomac', a['commander'], 2), 'Army of the West')
        s.spaces['Baltimore'].infantry['USA'] = 7      # too small to matter
        self.assertIsNone(_transfer_target(s, 'USA', 'Army of the Potomac', a['commander'], 2))

    def test_resource_seizure_that_takes_confederate_sw_to_zero_is_a_certain_win(self):
        from src.simulation.planner import ActionProposal, Assessment
        s = opening(seed=3, scenario='campaign')
        prepare_normal_dispatch(s)
        services = ap.AutoServices(s, GRAPH)
        view = policy_view(s, 'USA')
        target = 'Little Rock'
        p = ActionProposal('politics', 'USA', next(iter(view['own_hand'])), 'OC', 'POLITICS', target,
                           {'targets': [target]})
        base = Assessment(True, 'ok', {'meaningful': True}, True)
        dispatch = DISPATCHES[s.dispatch_state['USA']['deck']['current']]
        self.assertEqual(services._apply_urgency(view, dispatch, p, base).candidate_fields['urgency'], 3)
        from unittest import mock
        with mock.patch.object(ap, 'SW_FIRST', False):
            self.assertNotIn('tier', services._apply_urgency(view, dispatch, p, base).candidate_fields)
        with mock.patch.object(ap, 'SW_FIRST', True):
            fields = services._apply_urgency(view, dispatch, p, base).candidate_fields
        self.assertEqual(fields['tier'], -fields['known_sw_benefit'])   # 0.12 ordering
        view['sw']['CSA'] = {'value': 1, 'direction': '-'}
        fields = services._apply_urgency(view, dispatch, p, base).candidate_fields
        self.assertEqual((fields['urgency'], fields['future_victory_certain']), (1, True))

    def test_anaconda_focuses_the_zone_with_fewest_open_ports(self):
        from src.simulation.planner import ActionProposal
        s = opening(seed=3, scenario='campaign')
        prepare_normal_dispatch(s)
        services = ap.AutoServices(s, GRAPH)
        view = policy_view(s, 'USA')
        services.__dict__['_open_ports_cache'] = (None, None)
        services._open_ports = lambda: {'North Atlantic': ('Wilmington, NC',),
                                        'South Atlantic': ('Charleston, SC', 'Savannah'),
                                        'East Gulf': (), 'West Gulf': ('New Orleans', 'Sabine City')}
        card = next(iter(view['own_hand']))
        naval = lambda target: ActionProposal('naval', 'USA', card, 'OC', 'NAVAL', target,
                                              {'infantry': 2, 'origin': 'Fort Monroe'})
        remaining = 13 - view['turn']
        self.assertEqual(services._anaconda_closes(view, naval('Fort Fisher')), 2 * remaining)  # closes the zone
        self.assertEqual(services._anaconda_closes(view, naval('Wilmington, NC')), 2 * remaining)
        self.assertEqual(services._anaconda_closes(view, naval('Fort Sumter')), 0)           # not the focus zone

    def test_valley_force_is_the_unsupplied_force_with_the_largest_forage(self):
        from types import SimpleNamespace
        from src.simulation.phases import VALLEY
        s = opening(seed=3, scenario='campaign')
        for name in VALLEY:
            s.spaces[name].pc = 'CSA'
        big, small = 'Manassas', 'Nashville'   # Corps: Beauregard, A. Johnston
        s.spaces[big].infantry['CSA'], s.spaces[small].infantry['CSA'] = 14, 8
        cut = {big, small}
        services = SimpleNamespace(
            supply=lambda w, side, name: name not in cut,
            valley_loc=lambda w, side, name: True)
        self.assertEqual(ap._valley_force(services, s), big)
        services.valley_loc = lambda w, side, name: name != big
        self.assertEqual(ap._valley_force(services, s), small)
        s.event_flags['shenandoah_devastated'] = True
        self.assertIsNone(ap._valley_force(services, s))

    def test_initiative_reads_the_destination_of_a_planned_naval_activation(self):
        from unittest import mock
        s = new_1861_state(3, 'campaign')
        attach_known_map_properties(s, GRAPH)
        initialize_dispatches(s)
        TurnDriver(s).deal()
        card = min(s.hands['CSA'])
        naval = [({'movement_mode': 'naval', 'destination': 'New Orleans'}, ())]
        with mock.patch.object(ap, 'CAMPAIGNS', frozenset({card})), \
                mock.patch.object(ap.AutoServices, '_threats', lambda self, view, side: {'New Orleans': 'army'}), \
                mock.patch.object(ap, 'plan_campaign_activations', lambda *a, **k: naval), \
                mock.patch.object(ap.TurnDriver, 'choose_first') as first:
            ap._choose_initiative(s, ap.Deviations(), GRAPH)
        first.assert_called_once_with('CSA', campaign_card=card)

    def test_a_lone_unplayable_foreign_intervention_is_an_oc_with_no_operation(self):
        s = opening(seed=3, scenario='campaign')
        side = 'CSA'
        for zone in (s.deck.draw_pile, s.deck.discard, s.hands['USA'], s.hands['CSA']):
            if 82 in zone:
                zone.remove(82)
        s.deck.discard.extend(s.hands[side])
        s.hands[side][:] = [82]
        s.current_side = side
        s.validate()
        self.assertEqual(ap._idle_oc_card(s, side), 82)
        ap.play_oc_without_operation(s, side, 82)
        self.assertEqual(s.hands[side], [])
        self.assertIsNone(ap._idle_oc_card(s, 'USA'))       # a discardable card is held

    def test_attrition_applies_the_coastal_forage_ruling(self):
        # Settled ruling 24: a force in a coastal fort space does not forage.
        from types import SimpleNamespace
        from unittest import mock
        handlers = {}
        driver = SimpleNamespace(register_phase=lambda key, fn: handlers.__setitem__(key, fn), phase_handlers=handlers)
        services = SimpleNamespace(register_phases=lambda d, **k: None, supply=None, valley_loc=None, graph=GRAPH)
        seen = {}
        with mock.patch('src.simulation.phase_actions.resolve_attrition_with_choices',
                        lambda work, loc, **kw: seen.update(kw)), \
                mock.patch.object(ap, '_valley_force', lambda services, work: None):
            ap._register_phases(services, driver)
            handlers['attrition'](object())
        self.assertIs(seen['coastal_forage_exempt'], True)

    def test_no_pc_on_the_enemy_capital_before_its_flight(self):
        from src.simulation.planner import ActionProposal
        s = opening(seed=3, scenario='campaign')
        s.spaces['Richmond'].infantry['USA'], s.spaces['Richmond'].infantry['CSA'] = 2, 0
        services = ap.AutoServices(s, GRAPH)
        view = policy_view(s, 'USA')
        card = min((c for c in view['own_hand'] if c not in (81, 82)), key=lambda c: ap.CARDS[c]['ops'])
        targets = ['Richmond'] + sorted(n for n in s.spaces if n != 'Richmond')[:ap.CARDS[card]['ops'] - 1]
        p = ActionProposal('politics', 'USA', card, 'OC', 'POLITICS', 'Richmond', {'targets': targets})
        verdict = services._assess_politics(view, p)
        self.assertFalse(verdict.legal)
        self.assertIn('11.22', verdict.reason)

    def test_confederate_guard_values_resources_the_capital_and_attacks(self):
        from src.simulation.planner import ActionProposal
        s = opening(seed=3, scenario='campaign')
        services = ap.AutoServices(s, GRAPH)
        view = policy_view(s, 'CSA')
        self.assertEqual(services._csa_stake(view, 'Richmond'), 12 + 15)   # resource, capital and flight
        self.assertEqual(services._csa_stake(view, 'Memphis'), 5)
        def move(target, purpose='MANEUVER', infantry=2):
            return ActionProposal('move', 'CSA', 5, 'OC', purpose, target,
                                  {'infantry': infantry, 'route': ('X', target)})
        s.spaces['Memphis'].infantry['CSA'] = 0
        view = policy_view(s, 'CSA')
        self.assertGreaterEqual(services._csa_need(view, 'Memphis'), 2)           # a port
        self.assertEqual(services._csa_guard_value(view, move('Memphis'), {}), 5)
        s.spaces['Memphis'].infantry['CSA'] = 9                                   # well held: no guard needed
        view = policy_view(s, 'CSA')
        self.assertEqual(services._csa_guard_value(view, move('Memphis'), {}), 0)
        s.spaces['Memphis'].infantry['CSA'] = 0
        s.spaces['Memphis'].infantry['USA'] = 2                                   # a Union force on it
        view = policy_view(s, 'CSA')
        self.assertEqual(services._csa_guard_value(view, move('Memphis', 'ATTACK'), {'requires_battle': True}), 5)

    def test_the_wide_guard_holds_one_more_than_two_thirds(self):
        from unittest import mock
        from src.simulation.planner import _enemy_near
        s = opening(seed=3, scenario='campaign')
        s.spaces['Paducah'].infantry['USA'] = 9
        view = policy_view(s, 'CSA')
        near = _enemy_near(view, GRAPH, 'CSA', 'Memphis', 3)
        with mock.patch.object(ap, 'CSA_GUARD_WIDE', True):
            need = ap._csa_need(view, GRAPH, 'Memphis')
        self.assertEqual(need, max(2, -(-2 * near // 3) + 1) if near else 2)

    def test_confederate_pressure_values_the_third_pc_in_a_union_state(self):
        from src.simulation.planner import ActionProposal
        s = opening(seed=3, scenario='campaign')
        md = ['Annapolis', 'Baltimore', 'Frederick']
        s.spaces['Frederick'].infantry['USA'] = 0
        for n in md[:2]:
            s.spaces[n].pc = 'CSA'
        view = policy_view(s, 'CSA')
        third = md[2]
        p = ActionProposal('politics', 'CSA', 5, 'OC', 'POLITICS', third, {'targets': [third]})
        self.assertEqual(ap._csa_pressure_value(view, p), 5 * min(3, max(1, 13 - view['turn'])))
        s.spaces[md[1]].pc = None
        view = policy_view(s, 'CSA')
        self.assertEqual(ap._csa_pressure_value(view, p), 2)
        ohio = next(n for n, x in s.spaces.items() if x.state == 'Kentucky')
        self.assertEqual(ap._csa_pressure_value(view, ActionProposal('politics', 'CSA', 5, 'OC', 'POLITICS', ohio,
                                                                         {'targets': [ohio]})), 0)

    def test_the_fort_garrison_values_one_sp_in_an_empty_guard_fort(self):
        from unittest import mock
        from src.simulation.planner import ActionProposal
        s = opening(seed=3, scenario='campaign')
        for side in ('USA', 'CSA'):
            s.spaces['Fort Fisher'].infantry[side] = 0
        services = ap.AutoServices(s, GRAPH)
        view = policy_view(s, 'CSA')
        if view['spaces']['Fort Fisher']['control'] != 'CSA' if 'control' in view['spaces']['Fort Fisher'] else False:
            self.skipTest('Fort Fisher is not Confederate here')
        zones = {'North Atlantic': ('Wilmington, NC',), 'South Atlantic': (), 'East Gulf': (), 'West Gulf': ()}
        move = lambda n: ActionProposal('move', 'CSA', 5, 'OC', 'SUPPORT', 'Fort Fisher',
                                        {'infantry': n, 'route': ('Wilmington, NC', 'Fort Fisher')})
        remaining = max(1, 13 - view['turn'])
        with mock.patch.object(ap.AutoServices, '_open_ports', lambda self: zones):
            self.assertEqual(services._csa_fort_value(view, move(1)), 2 * remaining)
            self.assertEqual(services._csa_fort_value(view, move(2)), 0)      # 6.83: one SP only

    def test_the_port_guard_values_the_last_open_ports_of_a_zone(self):
        from unittest import mock
        s = opening(seed=3, scenario='campaign')
        services = ap.AutoServices(s, GRAPH)
        view = policy_view(s, 'CSA')
        zones = {'North Atlantic': ('Wilmington, NC',), 'South Atlantic': ('Charleston, SC', 'Savannah'),
                 'East Gulf': ('Mobile', 'Pensacola', 'St. Marks'), 'West Gulf': ('New Orleans', 'Sabine City')}
        remaining = max(1, 13 - view['turn'])
        with mock.patch.object(ap, 'CSA_PORTS', True), mock.patch.object(ap.AutoServices, '_open_ports', lambda self: zones):
            self.assertEqual(services._csa_stake(view, 'Wilmington, NC'), 2 * remaining)              # the last one
            self.assertEqual(services._csa_stake(view, 'Savannah'), remaining)                        # one of two
            self.assertEqual(services._csa_stake(view, 'Charleston, SC'),
                             ap._csa_stake(view, GRAPH, 'Charleston, SC') + remaining)               # and a resource
            self.assertEqual(services._csa_stake(view, 'Mobile'), ap._csa_stake(view, GRAPH, 'Mobile'))  # three open
        self.assertEqual(services._csa_stake(view, 'Wilmington, NC'), ap._csa_stake(view, GRAPH, 'Wilmington, NC'))

    def test_confederate_arrivals_go_to_exposed_stakes_first(self):
        from src.simulation.reinforcements import resolve_infantry_arrivals
        s = opening(seed=3, scenario='campaign')
        order = ap._csa_arrival_order(GRAPH)(policy_view(s, 'CSA'), 'CSA')['destination_order']
        self.assertTrue(order)
        stakes = [ap._csa_stake(policy_view(s, 'CSA'), GRAPH, n) for n in order]
        self.assertEqual(stakes, sorted(stakes, reverse=True))
        self.assertIsNone(ap._csa_arrival_order(GRAPH)(policy_view(s, 'USA'), 'USA'))
        before = {n: s.spaces[n].infantry['CSA'] for n in order}
        s.phase, s.turn = 'reinforcement_A_CSA', 2
        for side in ('USA', 'CSA'):
            s.deck.discard.extend(s.hands[side])
            s.hands[side][:] = []
        services = ap.AutoServices(s, GRAPH)
        resolve_infantry_arrivals(s, GRAPH, 'CSA', services.supply, choices={'destination_order': order},
                                  naval=services.naval(s))
        self.assertEqual(s.spaces[order[0]].infantry['CSA'], before[order[0]] + 1)

    def test_emancipation_push_needs_81_unqualified_and_six_total_sp(self):
        from src.simulation.planner import ActionProposal
        view = {'own_hand': [81], 'emancipation': False, 'own_special_eligibility': {'81': False},
                'spaces': {'Manassas': {'infantry': {'USA': 0, 'CSA': 3}, 'cavalry': []}}, 'cavalry': {}}
        p = ActionProposal('move', 'USA', 5, 'OC', 'ATTACK', 'Manassas', {'infantry': 3, 'cavalry': ()})
        self.assertTrue(ap._emancipation_push(view, p, {'requires_battle': True}))
        self.assertFalse(ap._emancipation_push(view, p, {'requires_battle': False}))
        view['own_special_eligibility']['81'] = True
        self.assertFalse(ap._emancipation_push(view, p, {'requires_battle': True}))

    def test_concrete_proposals_replace_the_placeholders(self):
        proposals = generate_proposals(self.view, GRAPH, self.dispatch, self.services)
        self.assertFalse([p for p in proposals if p.payload.get('selection_unresolved')])
        naval = [p for p in proposals if p.kind == 'naval']
        self.assertTrue(naval)
        for p in naval:
            self.assertEqual(set(p.payload), {'origin', 'destination', 'infantry', 'general', 'cavalry', 'path'})
            self.assertTrue(p.use == 'EC' or ap.CARDS[p.card_number]['ops'] == 3)

    def test_naval_assessment_is_read_only_and_a_legal_landing_executes(self):
        proposals = [p for p in generate_proposals(self.view, GRAPH, self.dispatch, self.services)
                     if p.kind == 'naval']
        before = self.state.canonical_hash()
        verdicts = [(p, self.services.assess(self.view, self.dispatch, p)) for p in proposals]
        self.assertEqual(before, self.state.canonical_hash())
        legal = [p for p, v in verdicts if v.legal is True]
        self.assertTrue(legal)
        landing = next(p for p in legal if p.purpose in {'NAVAL', 'MANEUVER', 'ATTACK'})
        work = deepcopy(self.state)
        runner = ap.AutoServices(work, GRAPH)
        runner.enable_responses()
        receipt = runner.execute(landing)
        self.assertEqual(receipt.details['plan']['destination'], landing.target)
        self.assertIn(landing.card_number, [e['card'] for e in work.logs if e.get('kind') == 'normal'])

    def test_unsupplied_landing_is_rejected_by_screen_f4(self):
        proposals = [p for p in generate_proposals(self.view, GRAPH, self.dispatch, self.services)
                     if p.kind == 'naval']
        reasons = {self.services.assess(self.view, self.dispatch, p).reason for p in proposals}
        self.assertTrue(any('F.4' in r for r in reasons), reasons)

    def test_relief_needs_a_named_command_gain(self):
        from src.simulation.autoplay_functions import relief_specs
        army = next(a for a, r in self.state.armies.items() if r['side'] == 'USA')
        space = self.state.armies[army]['space']
        commander = self.state.armies[army]['commander']
        other = next(g for g, r in self.state.generals.items() if r['side'] == 'USA' and not r['cavalry']
                     and r.get('status') == 'map' and r['space'] != space)
        origin = self.state.generals[other]['space']
        self.state.spaces[origin].generals.remove(other)
        self.state.spaces[space].generals.append(other)
        self.state.generals[other]['space'] = space
        self.state.generals[other]['strategy'] = 1
        self.assertEqual(relief_specs(self.services, policy_view(self.state, 'USA'), self.dispatch), [])
        self.state.generals[commander]['strategy'] = 4      # no held card can activate the Army now
        specs = relief_specs(self.services, policy_view(self.state, 'USA'), self.dispatch)
        self.assertEqual([(s['payload']['army'], s['payload']['commander']) for s in specs], [(army, other)])

    def test_reorganization_leads_a_large_leaderless_stack(self):
        from src.simulation.autoplay_functions import reorganization_specs
        target = 'Pittsburgh'
        self.assertFalse([g for g in self.state.spaces[target].generals])
        self.state.spaces[target].infantry['USA'] = 4
        specs = reorganization_specs(self.services, policy_view(self.state, 'USA'))
        self.assertTrue(specs)
        transfer = specs[0]['payload']['transfers'][0]
        self.assertEqual(transfer['route'][-1], target)
        work = deepcopy(self.state)
        proposal = next(p for p in generate_proposals(policy_view(self.state, 'USA'), GRAPH, self.dispatch,
                                                      self.services) if p.kind == 'reorganization')
        ap.AutoServices(work, GRAPH).execute(proposal)
        self.assertIn(transfer['general'], work.spaces[target].generals)

    def test_strategic_movement_fills_an_army_from_low_priority_donors(self):
        from src.simulation.autoplay_functions import strategic_transfers
        from src.simulation.reinforcements import resolve_strategic_movement
        state = new_1861_state(1, 'campaign')
        attach_known_map_properties(state, GRAPH)
        initialize_dispatches(state)
        state.turn, state.phase = 2, 'reinforcement_B_USA'
        services = ap.AutoServices(state, GRAPH)
        army_space = next(r['space'] for r in state.armies.values() if r['side'] == 'USA')
        before = state.spaces[army_space].infantry['USA']
        transfers = strategic_transfers(state, GRAPH, 'USA', services.supply, services.naval(state))
        self.assertTrue(transfers)
        self.assertTrue(all(t.destination == army_space for t in transfers))
        self.assertLessEqual(sum(t.infantry for t in transfers), 15)
        total = state.total_infantry('USA')
        resolve_strategic_movement(state, GRAPH, 'USA', transfers, services.supply, naval=services.naval(state))
        self.assertEqual(state.total_infantry('USA'), total)
        self.assertLessEqual(state.spaces[army_space].infantry['USA'], 15)
        self.assertGreater(state.spaces[army_space].infantry['USA'], before)

    def test_campaign_components_use_the_ledger_names(self):
        corps = {'kind': 'CORPS', 'commander': 'Grant', 'companions': ('Sherman',), 'cavalry': ('X',),
                 'army': None}
        self.assertEqual(ap._components(corps), ['general:Grant', 'general:Sherman', 'cavalry:X'])
        naval = {'kind': 'DIVISION', 'movement_mode': 'naval', 'origin': 'Cairo', 'general': None}
        self.assertEqual(ap._components(naval), ['naval:Cairo'])


    def test_state_conversion_has_its_12_1_1_facts(self):
        state = new_1861_state(1, 'campaign')
        attach_known_map_properties(state, GRAPH)
        initialize_dispatches(state)
        florida = [n for n, sp in state.spaces.items() if sp.state == 'Florida']
        for name in florida:
            space = state.spaces[name]
            space.pc = None if space.home_side == 'USA' else 'USA'
            if (space.resource_value or 0) > 0:
                space.resource_destroyed = True
                state.destroyed_resources.append(name)
        for name, space in state.spaces.items():
            if space.coastal_fort and any(state.spaces[p].state == 'Florida' for p in florida if p == name):
                space.pc = 'USA'
        state.turn, state.phase = 2, 'political_state'
        deviations = ap.Deviations()
        services = ap.AutoServices(state, GRAPH, deviations=deviations)
        driver = TurnDriver(state)
        with ap._Approximations(deviations, True):
            ap._register_phases(services, driver, deviations)
            driver.advance_phase()
        self.assertEqual(state.state_control['Florida'], 'USA')


class UnionPriorityTests(unittest.TestCase):
    """Autoplay 0.3: the Union Border State race and Union-state pressure."""

    def setUp(self):
        self.state = opening()
        prepare_normal_dispatch(self.state)
        self.dispatch = DISPATCHES[self.state.dispatch_state['USA']['deck']['current']]
        self.services = ap.AutoServices(self.state, GRAPH)

    def test_border_state_spaces_are_tier_3_until_first_control(self):
        from src.simulation.planner import _tier
        view = policy_view(self.state, 'USA')
        neutral = next(n for n, s in view['spaces'].items() if s['state'] == 'Kentucky' and s['pc'] is None
                       and s['home_side'] is None)
        self.assertEqual(_tier(view, GRAPH, 'USA', neutral), 3)
        self.state.border_first_control['Kentucky'] = 'CSA'
        self.state.state_control['Kentucky'] = 'CSA'
        self.assertNotEqual(_tier(policy_view(self.state, 'USA'), GRAPH, 'USA', neutral), 3)

    def test_reachable_border_politics_is_urgent(self):
        view = policy_view(self.state, 'USA')
        politics = [p for p in generate_proposals(view, GRAPH, self.dispatch, self.services)
                    if p.kind == 'politics' and view['spaces'][p.target]['state'] in {'Kentucky', 'Missouri', 'West Virginia'}]
        self.assertTrue(politics)
        verdicts = [self.services.assess(view, self.dispatch, p) for p in politics]
        urgent = [v for v in verdicts if v.legal and v.candidate_fields.get('urgency') == 3]
        self.assertTrue(urgent)
        self.assertTrue(all(v.candidate_fields.get('known_sw_benefit') in {5, 10} for v in urgent))

    def test_two_confederate_pcs_in_ohio_make_an_entry_urgent(self):
        ohio = sorted(n for n, s in self.state.spaces.items() if s.state == 'Ohio' and not s.infantry['USA']
                      and not s.generals and not s.fort)
        for name in ohio[:2]:
            self.state.spaces[name].pc = 'CSA'
        view = policy_view(self.state, 'USA')
        services = ap.AutoServices(self.state, GRAPH)
        entries = [p for p in generate_proposals(view, GRAPH, self.dispatch, services)
                   if p.kind == 'move' and p.target in ohio[:2] and p.payload.get('infantry', 0) > 0]
        self.assertTrue(entries)
        verdicts = [services.assess(view, self.dispatch, p) for p in entries]
        self.assertTrue(any(v.legal and v.candidate_fields.get('urgency') == 3 for v in verdicts),
                        {v.reason for v in verdicts})

    def test_exposed_union_garrison_keeps_its_last_infantry(self):
        from src.simulation.autoplay_functions import soft_guard
        name = next(n for n, s in self.state.spaces.items() if s.state == 'Ohio' and s.infantry['USA'] > 0)
        other = next(n for n, s in self.state.spaces.items() if s.state == 'Ohio' and n != name
                     and not s.infantry['USA'] and not s.fort)
        self.state.spaces[other].pc = 'CSA'
        self.assertEqual(soft_guard(self.state, GRAPH, 'USA', name), 1)


    def test_union_first_border_state_is_cleared_late_in_the_campaign(self):
        state = opening(scenario='campaign')
        prepare_normal_dispatch(state)
        dispatch = DISPATCHES[state.dispatch_state['USA']['deck']['current']]
        kentucky = sorted(n for n, s in state.spaces.items() if s.state == 'Kentucky' and s.pc is None
                          and s.home_side is None and not s.infantry['USA'] and not s.infantry['CSA']
                          and not s.fort)
        state.border_first_control['Kentucky'] = 'USA'
        state.state_control['Kentucky'] = 'USA'
        for name in kentucky[:2]:
            state.spaces[name].pc = 'CSA'
        for name in kentucky[2:9]:
            state.spaces[name].pc = 'USA'
        self.assertFalse(ap._clearing_urgent(policy_view(state, 'USA'), kentucky[0]))
        state.turn = 11
        view = policy_view(state, 'USA')
        self.assertTrue(ap._clearing_urgent(view, kentucky[0]))
        from src.simulation.planner import _tier
        self.assertEqual(_tier(view, GRAPH, 'USA', kentucky[0]), 3)


    def test_conversion_focus_is_the_state_with_fewest_outstanding_conditions(self):
        from src.simulation.planner import conversion_focus, _tier
        state = opening(scenario='campaign')
        view = policy_view(state, 'USA')
        focus = conversion_focus(view, GRAPH)
        self.assertEqual(focus['state'], 'Texas')       # 3 spaces + Marshall + Sabine City
        self.assertEqual(_tier(view, GRAPH, 'USA', 'Nacodoches'), 3)
        state.state_control['Texas'] = 'USA'
        self.assertNotEqual(conversion_focus(policy_view(state, 'USA'), GRAPH)['state'], 'Texas')

    def test_a_large_union_army_drives_towards_the_nearest_objective(self):
        from src.simulation.planner import (_drive_objectives, _drive_paths, _drive_proposals, _enemy_near,
                                            _formations, _sp, DRIVE_MIN_INFANTRY, DRIVE_RATIO)
        state = opening(scenario='campaign')
        army = next(r for r in state.armies.values() if r['side'] == 'USA')
        origin = army['space']
        state.spaces[origin].infantry['USA'] = 30
        view = policy_view(state, 'USA')
        card = max(view['own_hand'], key=lambda n: (ap.CARDS[n]['ops'], n))
        drives = _drive_proposals(view, GRAPH, self.dispatch, card,
                                  _formations(view, GRAPH, self.dispatch, card), {})
        self.assertTrue(drives)
        objectives = _drive_objectives(view, GRAPH)
        dist, _prev = _drive_paths(view, GRAPH, 'USA', origin)
        drive = max(p.payload['infantry'] for p in drives)
        weak = [n for n in objectives if n in dist and
                DRIVE_RATIO * max(_sp(view, 'CSA', n), _enemy_near(view, GRAPH, 'USA', n, 1)) <= drive]
        goal = min(weak, key=lambda n: (dist[n], -objectives[n], n))
        for p in drives:
            self.assertEqual((p.kind, p.package, p.target_tier, p.payload['kind']), ('move', 'field', 3, 'ARMY'))
            self.assertGreaterEqual(p.payload['infantry'], DRIVE_MIN_INFANTRY)
            self.assertEqual(p.payload['route'][0], origin)
            self.assertEqual(p.plays_to_benefit, 1 + dist[goal] - (len(p.payload['route']) - 1))
            # The Union capital keeps the largest enemy stack within two spaces.
            if origin == view['capitals']['USA']:
                self.assertLessEqual(p.payload['infantry'], 30 - _enemy_near(view, GRAPH, 'USA', origin, 2))
        # The proposals reach the planner with the drive rank.
        services = ap.AutoServices(state, GRAPH)
        ids = {p.id for p in drives}
        planned = [p for p in generate_proposals(view, GRAPH, self.dispatch, services) if p.id in ids]
        self.assertEqual(len(planned), len(drives))
        self.assertTrue(all(p.target_tier == 3 for p in planned))

    def test_drives_join_the_sw_order_at_their_goal_value(self):
        from unittest import mock
        from src.simulation import planner as pl
        state = opening(scenario='campaign')
        army = next(r for r in state.armies.values() if r['side'] == 'USA')
        state.spaces[army['space']].infantry['USA'] = 30
        view = policy_view(state, 'USA')
        card = max((n for n in view['own_hand'] if n not in (81, 82)), key=lambda n: (ap.CARDS[n]['ops'], n))
        forms = pl._formations(view, GRAPH, self.dispatch, card)
        with mock.patch.object(pl, 'DRIVE_SW', True):
            drives = pl._drive_proposals(view, GRAPH, self.dispatch, card, forms, {})
        self.assertTrue(drives)
        objectives = pl._drive_objectives(view, GRAPH)
        for p in drives:
            goal = p.payload['drive_goal']
            flight = pl.CAPITAL_FLIGHT_SW if goal == view['capitals']['CSA'] else 0
            self.assertEqual(p.payload['drive_value'], objectives[goal] + flight)
        services = ap.AutoServices(state, GRAPH)
        with mock.patch.object(ap, 'DRIVE_SW', True), mock.patch.object(ap, 'SW_FIRST', True):
            ranked = [services.assess(view, self.dispatch, p) for p in drives]
        ranked = [a.candidate_fields for a in ranked if a.legal and a.candidate_fields.get('urgency') == 3]
        self.assertTrue(ranked)
        self.assertTrue(all(f['tier'] == -f['known_sw_benefit'] < 0 for f in ranked))
        # The annotations never reach the military instructions.
        legal = next(p for p in drives if services.assess(view, self.dispatch, p).legal)
        services.enable_responses()
        services.execute(legal)
        self.assertNotEqual(state.spaces[army['space']].infantry['USA'], 30)

    def test_no_drive_in_the_1861_scenario(self):
        from src.simulation.planner import _drive_proposals, _formations
        view = policy_view(self.state, 'USA')
        card = sorted(view['own_hand'])[0]
        self.assertEqual(_drive_proposals(view, GRAPH, self.dispatch, card,
                                          _formations(view, GRAPH, self.dispatch, card), {}), [])


if __name__ == '__main__':
    unittest.main()
