"""Independent route/departure and real event-selector integration audit."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.simulation.state import new_1861_state
from src.simulation.turns import TurnDriver
from src.simulation.graph import MapGraph
from src.simulation.services import RulesServices
from src.simulation.reorganization import GeneralTransfer, prepare_reorganization, play_prepared_reorganization
from src.simulation.board_events import prepare_board_event


def card_position(side, card):
    s = new_1861_state(162)
    s.deck.draw_pile.remove(card); s.hands[side] = [card]
    s.phase = 'strategy'; s.current_side = side
    return s


def departure_position():
    s = card_position('USA', 15)
    for space in s.spaces.values():
        space.infantry = {'USA': 0, 'CSA': 0}; space.generals = []; space.army = None
    for g in s.generals.values():
        g.update(status='future', space=None, revealed=False)
    s.armies = {}
    s.spaces['Manassas'].infantry['USA'] = 6; s.spaces['Manassas'].pc = 'CSA'
    s.spaces['Wilderness'].infantry['USA'] = 1; s.spaces['Wilderness'].pc = 'USA'
    for g in ('Grant', 'Sherman', 'Thomas'):
        s.generals[g].update(status='map', space='Manassas', revealed=True)
    s.spaces['Manassas'].generals = ['Grant', 'Sherman', 'Thomas']; s.spaces['Manassas'].army = 'Army of the Potomac'
    s.armies['Army of the Potomac'] = {'side': 'USA', 'space': 'Manassas', 'commander': 'Grant',
        'subordinates': ['Sherman', 'Thomas'], 'cavalry': []}
    graph = MapGraph.load()
    road = next(e for e in graph.edges if {e['a'], e['b']} == {'Manassas', 'Wilderness'} and 'road' in e['modes'])
    transfer = GeneralTransfer('Thomas', ('Manassas', 'Wilderness'), (road['source_record_id'],), 'road')
    s.validate()
    return s, graph, transfer


def source_hashes():
    paths = ['src/simulation/services.py', 'src/simulation/reorganization.py',
             'src/simulation/board_events.py', 'research/pass13_services_review.py']
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}


def record_first_execution():
    out = ROOT / 'evidence/pass13/services_review_first_execution.json'
    if out.exists():
        raise RuntimeError('The retained first-execution receipt may not be overwritten')
    rows = []
    s, g, transfer = departure_position(); before = s.canonical_hash()
    try:
        prepare_reorganization(s, g, 'USA', 15, (transfer,))
        result = {'accepted': True}
    except Exception as exc:
        result = {'accepted': False, 'exception': type(exc).__name__, 'message': str(exc)}
    rows.append({'case': '5.66 legal road departure from enemy-PC origin', 'expected': 'Thomas may leave Manassas for friendly Wilderness',
                 'observed': result, 'actual_state_unchanged': before == s.canonical_hash()})
    for n, side, affected, count in ((20, 'CSA', 'USA', 2), (31, 'USA', 'CSA', 2), (39, 'CSA', 'USA', 3)):
        s = card_position(side, n)
        if n == 31:
            s.spaces['Richmond'].infantry['CSA'] += 1; s.spaces['Manassas'].infantry['CSA'] -= 1
        services = RulesServices(s)
        chooser = 'USA' if n in {31, 39} else side
        choices = services.event_context().loss_selector(s.public_view(chooser), n, affected, count)
        try:
            prepare_board_event(s, side, n, {}, services.event_context())
            accepted = {'accepted': True}
        except Exception as exc:
            accepted = {'accepted': False, 'exception': type(exc).__name__, 'message': str(exc)}
        rows.append({'case': f'actual card{n} chooser constraints', 'selected': choices, 'observed': accepted})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'scope': 'Actual first independent execution; root may already have applied reported source fixes; no games',
        'hashes': source_hashes(), 'cases': rows}, indent=2) + '\n')
    print(json.dumps({'first_execution_receipt': str(out), 'cases': rows}, indent=2))


class ServicesReview(unittest.TestCase):
    def test_general_can_leave_enemy_controlled_origin_by_actual_road(self):
        s, g, transfer = departure_position(); before = s.canonical_hash()
        p = prepare_reorganization(s, g, 'USA', 15, (transfer,))
        self.assertEqual(s.canonical_hash(), before)
        play_prepared_reorganization(TurnDriver(s), g, p)
        self.assertEqual(s.generals['Thomas']['space'], 'Wilderness')
        self.assertEqual(s.spaces['Manassas'].infantry['USA'], 6)
        self.assertEqual(s.spaces['Wilderness'].infantry['USA'], 1)
        self.assertEqual(s.deck.discard, [15]); self.assertEqual(s.normal_round['USA'], 1)

    def test_general_still_cannot_enter_enemy_controlled_destination(self):
        s, g, transfer = departure_position(); s.spaces['Wilderness'].pc = 'CSA'
        before = s.canonical_hash()
        self.assertRaises(ValueError, prepare_reorganization, s, g, 'USA', 15, (transfer,))
        self.assertEqual(s.canonical_hash(), before)

    def test_arms_delay_selector_distinct_and_no_last_sp(self):
        s = card_position('CSA', 20); services = RulesServices(s)
        chosen = services.event_context().loss_selector(s.public_view('CSA'), 20, 'USA', 2)
        self.assertEqual(len(chosen), 2); self.assertEqual(len(set(chosen)), 2)
        self.assertTrue(all(s.spaces[n].infantry['USA'] + len(s.spaces[n].cavalry) > 1 for n in chosen))
        prepare_board_event(s, 'CSA', 20, {}, services.event_context())

    def test_contraband_selector_distinct_actual_spaces(self):
        s = card_position('USA', 31)
        s.spaces['Richmond'].infantry['CSA'] += 1; s.spaces['Manassas'].infantry['CSA'] -= 1
        services = RulesServices(s)
        chosen = services.event_context().loss_selector(s.public_view('USA'), 31, 'CSA', 2)
        self.assertEqual(len(chosen), 2); self.assertEqual(len(set(chosen)), 2)
        prepare_board_event(s, 'USA', 31, {}, services.event_context())

    def test_draft_riots_selector_obeys_actual_printed_preferred_geography(self):
        s = card_position('CSA', 39); services = RulesServices(s)
        chosen = services.event_context().loss_selector(s.public_view('USA'), 39, 'USA', 3)
        self.assertTrue(all(s.spaces[n].state in {'Pennsylvania', 'Maryland', 'New Jersey', 'DC'} for n in chosen))
        prepare_board_event(s, 'CSA', 39, {}, services.event_context())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--record-first-execution', action='store_true')
    args = parser.parse_args()
    if args.record_first_execution:
        record_first_execution(); return 0
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ServicesReview))
    out = ROOT / 'evidence/pass13/services_review.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'scope': 'Independent source-derived service/reorganization contracts; no completed games',
        'tests_run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
        'passed': result.wasSuccessful(), 'source_hashes': source_hashes()}, indent=2) + '\n')
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
