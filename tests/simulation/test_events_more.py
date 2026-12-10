"""Rule witnesses for the events added in events_more (2006 GMT card list)."""
import unittest

from src.simulation.board_events import BoardEventContext, play_board_event, prepare_board_event
from src.simulation.graph import MapGraph
from src.simulation.services import RulesServices
from src.simulation.state import new_1861_state
from src.simulation.turns import TurnDriver
from src.simulation.events_more import within, RESPONSE_ONLY_IDS

GRAPH = MapGraph.load()


def fixture(number, side='USA'):
    s = new_1861_state(13001, 'campaign')
    for name, node in GRAPH.nodes.items():
        s.spaces[name].resource_value = node['properties']['resource_value']
    if number in s.deck.draw_pile:
        s.deck.draw_pile.remove(number)
    else:
        other = 'CSA' if side == 'USA' else 'USA'
        s.hands[other].remove(number)
        s.hands[other].append(s.deck.draw_pile.pop())
    s.hands[side].append(number)
    s.phase = 'strategy'
    s.current_side = side
    s.validate()
    return s


def services(s):
    return RulesServices(s, GRAPH, local_connectivity_complete=True)


def ctx(s):
    return services(s).event_context()


def clear(s, name):
    sp = s.spaces[name]
    for side in ('USA', 'CSA'):
        sp.infantry[side] = 0
    for c in list(sp.cavalry):
        sp.cavalry.remove(c)
        del s.cavalry[c]
    for g in list(sp.generals):
        sp.generals.remove(g)
        s.generals[g].update(status='future', space=None)
    if sp.army:
        del s.armies[sp.army]
        sp.army = None


def off_map(s, side, cavalry=False, skip=()):
    return next(g for g, x in sorted(s.generals.items()) if x['side'] == side and bool(x['cavalry']) == cavalry
                and x.get('space') is None and x['status'] != 'killed' and g not in skip)


def place_general(s, name, space):
    s.generals[name].update(status='map', space=space, revealed=True)
    s.spaces[space].generals.append(name)


def place_brigade(s, side, space):
    name = off_map(s, side, cavalry=True)
    place_general(s, name, space)
    s.spaces[space].cavalry.append(name)
    s.cavalry[name] = {'side': side, 'space': space, 'general': name, 'sp': 1}
    return name


def make_army(s, name, side, space, infantry, count):
    s.spaces[space].infantry[side] = infantry
    s.spaces[space].pc = side if s.spaces[space].home_side != side else None
    chosen = []
    for _ in range(count):
        chosen.append(off_map(s, side, skip=chosen))
    chosen.sort(key=lambda g: (-(s.generals[g]['political'] or 0), g))
    for g in chosen:
        place_general(s, g, space)
    s.spaces[space].army = name
    s.armies[name] = {'side': side, 'space': space, 'commander': chosen[0],
                      'subordinates': chosen[1:], 'cavalry': [], 'elite': 0}
    return chosen


class ExtraEventTests(unittest.TestCase):
    def test_confederate_desertion_runs_attrition_then_forage_without_loc(self):
        s = fixture(124)
        clear(s, 'Nashville')
        s.spaces['Nashville'].infantry['CSA'] = 10
        before = s.total_infantry('CSA')
        r = play_board_event(TurnDriver(s), 'USA', 124, {'target': 'Nashville'}, ctx(s))
        record = r.details['attrition']
        self.assertGreaterEqual(record['normal_loss'], 1)
        self.assertEqual(s.total_infantry('CSA'), before - record['normal_loss'] - record['forage_loss'])
        self.assertIn(124, s.deck.removed)

    def test_costly_mistake_kills_or_wounds_a_random_subordinate(self):
        s = fixture(4)
        clear(s, 'Manassas')
        chosen = make_army(s, 'Army of Northern Virginia', 'CSA', 'Manassas', 8, 3)
        s.validate()
        r = play_board_event(TurnDriver(s), 'USA', 4, {'army': 'Army of Northern Virginia'}, ctx(s))
        casualty = r.details['general_casualties'][0]
        self.assertIn(casualty['general'], chosen[1:])
        self.assertNotIn(casualty['general'], s.spaces['Manassas'].generals)

    def test_mosby_removes_union_pcs_near_winchester_only(self):
        s = fixture(15, 'CSA')
        reach = within(s, GRAPH, 'Winchester, VA', 2)
        targets = sorted(n for n in reach if s.spaces[n].state == 'Virginia' and n != 'Winchester, VA')[:2]
        for n in targets:
            s.spaces[n].pc = 'USA'
        play_board_event(TurnDriver(s), 'CSA', 15, {'targets': targets}, ctx(s))
        self.assertTrue(all(s.spaces[n].pc is None for n in targets))
        far = fixture(15, 'CSA')
        far.spaces['Norfolk'].pc = 'USA'
        with self.assertRaises(ValueError):
            play_board_event(TurnDriver(far), 'CSA', 15, {'targets': ['Norfolk']}, ctx(far))

    def test_wilsons_raid_destroys_a_resource_that_griersons_cannot_take(self):
        for number, allowed in ((111, True), (16, False)):
            s = fixture(number)
            s.spaces['Bowling Green'].pc = 'USA'
            clear(s, 'Bowling Green')
            brigade = place_brigade(s, 'USA', 'Bowling Green')
            clear(s, 'Nashville')
            s.validate()
            sw = s.sw['CSA']['value']
            choice = {'brigade': brigade, 'targets': ['Nashville']}
            if allowed:
                play_board_event(TurnDriver(s), 'USA', number, choice, ctx(s))
                self.assertTrue(s.spaces['Nashville'].resource_destroyed)
                self.assertEqual(s.control_of('Nashville'), 'USA')
                self.assertLess(s.sw['CSA']['value'], sw)
            else:
                with self.assertRaises(ValueError):
                    play_board_event(TurnDriver(s), 'USA', number, choice, ctx(s))

    def test_baltimore_revolts_needs_a_vacant_baltimore(self):
        s = fixture(92, 'CSA')
        clear(s, 'Baltimore')
        play_board_event(TurnDriver(s), 'CSA', 92, {}, ctx(s))
        self.assertEqual(s.control_of('Baltimore'), 'CSA')
        occupied = fixture(92, 'CSA')
        occupied.spaces['Baltimore'].infantry['USA'] = 1
        with self.assertRaises(ValueError):
            play_board_event(TurnDriver(occupied), 'CSA', 92, {}, ctx(occupied))

    def test_galveston_retakes_an_ungarrisoned_union_coastal_fort_without_sw(self):
        s = fixture(115, 'CSA')
        clear(s, 'Fort Pickens')
        s.spaces['Pensacola'].infantry['CSA'] = max(1, s.spaces['Pensacola'].infantry['CSA'])
        s.validate()
        sw = (s.sw['USA']['value'], s.sw['CSA']['value'])
        play_board_event(TurnDriver(s), 'CSA', 115, {'port': 'Pensacola'}, ctx(s))
        self.assertEqual(s.control_of('Fort Pickens'), 'CSA')
        self.assertEqual(s.spaces['Fort Pickens'].infantry['CSA'], 1)
        self.assertEqual((s.sw['USA']['value'], s.sw['CSA']['value']), sw)

    def test_political_crisis_relieves_without_the_relief_cost(self):
        s = fixture(74)
        army = next(n for n, a in s.armies.items() if a['side'] == 'USA')
        space = s.armies[army]['space']
        new = off_map(s, 'USA')
        place_general(s, new, space)
        s.armies[army]['subordinates'].append(new)
        s.validate()
        sw = s.sw['USA']['value']
        r = play_board_event(TurnDriver(s), 'USA', 74, {'branch': 'relieve', 'army': army, 'commander': new,
                                                         'disposition': 'demote'}, ctx(s))
        self.assertEqual(s.armies[army]['commander'], new)
        self.assertEqual(sw - s.sw['USA']['value'], 2 * len(r.details['bypassed_generals']))

    def test_shiloh_concentrates_by_rail_then_attacks(self):
        from src.simulation.controller import initialize_dispatches, prepare_normal_dispatch, DISPATCHES
        from src.simulation.planner import _concentration_choices, ActionProposal
        s = fixture(100, 'CSA')
        initialize_dispatches(s)
        dispatch = DISPATCHES[prepare_normal_dispatch(s)]
        clear(s, 'Fredericksburg')
        s.spaces['Fredericksburg'].pc = 'USA'
        s.spaces['Fredericksburg'].infantry['USA'] = 1
        s.validate()
        svc = services(s)
        svc.enable_responses()
        view = s.public_view('CSA')
        choices = _concentration_choices(view, GRAPH, dispatch, 100)
        self.assertTrue(choices)
        target, choice = choices[0]
        moved = sum(n for _o, n in choice['transfers'])
        self.assertTrue(1 <= moved <= 5)
        proposal = ActionProposal('event', 'CSA', 100, 'EC', 'EVENT', target, {'choices': choice})
        verdict = svc.assess(view, dispatch, proposal)
        self.assertTrue(verdict.legal)
        self.assertTrue(verdict.candidate_fields.get('requires_battle'))
        receipt = svc.execute(proposal)
        self.assertEqual(len(receipt.details['transfers']), len(choice['transfers']))
        self.assertIn(100, s.deck.discard)

    def _richmond_fixture(self, side):
        s = fixture(3, side)
        for name, a in list(s.armies.items()):
            if a['side'] == 'USA':
                clear(s, a['space'])
        clear(s, 'Fredericksburg')
        make_army(s, 'Army of the Potomac', 'USA', 'Fredericksburg', 6, 2)
        while len(s.hands['USA']) < 3:
            s.hands['USA'].append(next(c for c in s.deck.draw_pile if c not in (14, 81, 82)))
            s.deck.draw_pile.remove(s.hands['USA'][-1])
        s.validate()
        return s

    def test_forward_to_richmond_confederate_play_forces_the_union_march(self):
        from src.simulation.events_richmond import DUE, choices_for, richmond_distance
        from src.simulation.planner import ActionProposal
        from src.simulation.controller import initialize_dispatches, prepare_normal_dispatch, DISPATCHES
        s = self._richmond_fixture('CSA')
        union_before = len(s.hands['USA'])
        play_board_event(TurnDriver(s), 'CSA', 3, {}, ctx(s))
        self.assertTrue(s.event_flags[DUE])
        self.assertEqual(len(s.hands['USA']), union_before)       # one random discard, plus #3
        self.assertIn(3, s.hands['USA'])
        self.assertEqual(s.current_side, 'USA')
        other = next(c for c in s.hands['USA'] if c != 3)
        with self.assertRaises(ValueError):
            TurnDriver(s).play_normal('USA', other, 'DISCARD')     # 4.26: #3 is the card play
        view = s.public_view('USA')
        (target, choice, _m), = choices_for(view, GRAPH, forced=True)
        dist = richmond_distance(s, GRAPH)
        start = dist['Fredericksburg']
        initialize_dispatches(s)
        dispatch = DISPATCHES[prepare_normal_dispatch(s)]
        svc = services(s)
        svc.enable_responses()
        proposal = ActionProposal('event', 'USA', 3, 'EC', 'EVENT', target, {'choices': choice})
        self.assertTrue(svc.assess(view, dispatch, proposal).legal)
        receipt = svc.execute(proposal)
        self.assertNotIn(DUE, s.event_flags)
        self.assertIn(3, s.deck.discard)
        endpoint = receipt.details['activation']['endpoint']
        self.assertLess(dist[endpoint], start)
        self.assertEqual(s.current_side, 'CSA' if s.hands['CSA'] else 'USA')

    def test_the_forced_march_forecast_passes_a_ten_to_one_overrun(self):
        # 5.72: a stack a tenth of the march's size is overrun with no CRT
        # battle; the forecast goes on to the march's first real battle.
        from types import SimpleNamespace
        from src.simulation.events_richmond import choices_for
        s = self._richmond_fixture('USA')
        s.spaces['Fredericksburg'].infantry['USA'] = 15
        (_t, choice, _m), = choices_for(s.public_view('USA'), GRAPH, forced=True)
        route = [st['destination'] for st in choice['steps'] if st['action'] == 'move']
        if len(route) < 2 or s.spaces[route[0]].fort or s.spaces[route[0]].coastal_fort:
            self.skipTest('no intermediate open space on the march')
        clear(s, route[0])
        s.spaces[route[0]].infantry['CSA'] = 1
        s.validate()
        army = s.armies['Army of the Potomac']
        formation = {'kind': 'ARMY', 'side': 'USA', 'space': 'Fredericksburg', 'infantry': 15,
                     'generals': tuple(g for g in s.spaces['Fredericksburg'].generals if s.generals[g]['side'] == 'USA'),
                     'cavalry': (), 'army': 'Army of the Potomac', 'commander': army['commander'], 'elite': army.get('elite', 0)}
        plan = SimpleNamespace(origin='Fredericksburg', side='USA', formation=lambda: dict(formation),
                               steps=tuple(SimpleNamespace(action='move', destination=n) for n in route))
        forecast = services(s)._first_battle_forecast(s, plan)
        if any(s.spaces[n].infantry['CSA'] for n in route[1:]):
            self.assertTrue(forecast['requires_battle'])
        else:
            self.assertEqual(forecast, {})

    def test_forward_to_richmond_moves_at_most_an_armys_fifteen_sp(self):
        from src.simulation.events_richmond import choices_for, prepare_forward_to_richmond
        u = self._richmond_fixture('USA')
        u.spaces['Fredericksburg'].infantry['USA'] = 40
        u.validate()
        (_t, choice, meta), = choices_for(u.public_view('USA'), GRAPH, forced=False) or [(None, None, None)]
        if choice is None:
            choice = {'army': 'Army of the Potomac', 'steps': []}
        _work, plan, _reason = prepare_forward_to_richmond(u, GRAPH, choice)
        self.assertEqual(plan.infantry + len(plan.cavalry), 15)

    def test_forward_to_richmond_gates_and_path(self):
        from src.simulation.events_richmond import prepare_forward_to_richmond
        s = self._richmond_fixture('CSA')
        s.deck.draw_pile.extend(s.hands['USA'])
        s.hands['USA'].clear()
        s.validate()
        with self.assertRaises(ValueError):                     # 4.65
            prepare_board_event(s, 'CSA', 3, {}, ctx(s))
        s = self._richmond_fixture('CSA')
        s.armies['Army of the Potomac']['commander'] = None      # 4.63 default commander
        s.armies['Army of the Potomac']['subordinates'] = []
        with self.assertRaises(ValueError):
            prepare_board_event(s, 'CSA', 3, {}, ctx(s))
        u = self._richmond_fixture('USA')
        step = lambda a, b: next({'action': 'move', 'destination': b, 'edge_id': e['source_record_id'],
                                  'mode': e['modes'][0]} for o, e in GRAPH.structural_neighbors(a, mode='land', turn=u.turn) if o == b)
        away = next(o for o, _e in GRAPH.structural_neighbors('Fredericksburg', mode='land', turn=u.turn)
                    if o in ('Aquia Creek', 'Manassas', 'Warrenton'))
        with self.assertRaises(ValueError):                     # not toward Richmond
            prepare_forward_to_richmond(u, GRAPH, {'army': 'Army of the Potomac', 'steps': [step('Fredericksburg', away)]})
        from src.simulation.events_richmond import richmond_distance
        dist = richmond_distance(u, GRAPH)
        first = next(o for o, _e in GRAPH.structural_neighbors('Fredericksburg', mode='land', turn=u.turn)
                     if dist.get(o) == dist['Fredericksburg'] - 1)
        if dist['Fredericksburg'] > 1:
            with self.assertRaises(ValueError):                 # stops short of Richmond with MP left
                prepare_forward_to_richmond(u, GRAPH, {'army': 'Army of the Potomac', 'steps': [step('Fredericksburg', first)]})

    def test_a_force_mid_move_does_not_count_toward_the_stationary_general_limit(self):
        s = fixture(1)
        clear(s, 'Lewisburg')
        s.spaces['Lewisburg'].infantry['CSA'] = 2
        movers = [off_map(s, 'CSA'), None]
        movers[1] = off_map(s, 'CSA', skip=movers)
        stay = [off_map(s, 'CSA', skip=movers)]
        stay.append(off_map(s, 'CSA', skip=movers + stay))
        for g in movers + stay:
            place_general(s, g, 'Lewisburg')
        with self.assertRaises(ValueError):          # 4 generals, 2 SP: over 5.34 at rest
            s.validate()
        s.validate(density=False)                    # mid-battle, before the 7.6 repair
        s.validate(in_transit={'space': 'Lewisburg', 'generals': movers, 'sp': 1})
        # The movement handler marks the live work state; clones keep the mark.
        from src.simulation.military import _mark_transit
        _mark_transit(s, {'generals': movers, 'infantry': 1, 'cavalry': (), 'army': None}, 'Lewisburg')
        clone = s.clone()
        self.assertEqual(clone.canonical_hash(), s.canonical_hash())

    def test_galveston_displaces_a_lone_union_general_from_the_fort(self):
        s = fixture(115, 'CSA')
        fort, port = 'Fort Monroe', 'Norfolk'
        clear(s, fort)
        s.spaces[fort].pc = None if s.spaces[fort].home_side == 'USA' else 'USA'
        s.spaces[port].infantry['CSA'] = max(1, s.spaces[port].infantry['CSA'])
        g = off_map(s, 'USA')
        place_general(s, g, fort)
        s.validate()
        play_board_event(TurnDriver(s), 'CSA', 115, {'port': port}, ctx(s))
        self.assertNotIn(g, s.spaces[fort].generals)
        self.assertEqual(s.spaces[fort].infantry['CSA'], 1)

    def test_response_only_cards_have_no_normal_round_event(self):
        for number in sorted(RESPONSE_ONLY_IDS):
            side = 'CSA' if number in {89, 107, 112} else 'USA'
            s = fixture(number, side)
            with self.assertRaises((ValueError, Exception)):
                prepare_board_event(s, side, number, {}, ctx(s))


if __name__ == '__main__':
    unittest.main()
