"""Public tactical response integration positions; no complete games."""
from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
import random
import unittest

from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.turns import TurnDriver
from src.simulation.graph import MapGraph
from src.simulation.controller import initialize_dispatches
from src.simulation.response_policy import ResponsePolicy
from src.simulation.responses import RetreatCandidate, RetreatChoices
from src.simulation.battle import resolve_land_battle
from src.simulation.naval_retreat import naval_retreat_choices, execute_naval_retreat
from src.simulation.services import RulesServices
from src.simulation.runner import attach_known_map_properties


ROOT = Path(__file__).resolve().parents[2]
DISPATCHES = json.loads((ROOT / 'data/dispatch_decks.json').read_text())['cards']


def blank(seed=1):
    s = new_1861_state(seed)
    for space in s.spaces.values():
        space.infantry = {'USA': 0, 'CSA': 0}; space.generals = []; space.cavalry = []; space.army = None
    for general in s.generals.values():
        general.update(status='future', space=None, revealed=False)
    s.armies = {}; s.cavalry = {}
    s.phase = 'strategy'; s.current_side = 'USA'
    initialize_dispatches(s)
    return s


def put(s, side, space, infantry, generals=(), *, army=None, commander=None, cavalry=(), elite=0):
    s.spaces[space].infantry[side] = infantry; s.spaces[space].pc = side
    names = tuple(generals) + tuple(c for c in cavalry if c not in generals)
    for name in names:
        s.generals[name].update(status='map', space=space, revealed=True)
    s.spaces[space].generals = list(names); s.spaces[space].cavalry = list(cavalry)
    for c in cavalry:
        s.cavalry[c] = {'side': side, 'space': space, 'general': c, 'sp': 1}
    if army:
        s.spaces[space].army = army
        s.armies[army] = {'side': side, 'space': space, 'commander': commander,
            'subordinates': [n for n in names if n != commander], 'cavalry': list(cavalry), 'elite': elite}
    return {'kind': 'ARMY' if army else 'CORPS' if names else 'DIVISION', 'side': side,
        'space': space, 'army': army, 'commander': commander or (names[0] if names else None),
        'infantry': infantry, 'generals': names, 'cavalry': tuple(cavalry), 'elite': elite}


def ongoing(s, actor, card, *, usa=(), csa=(), use='OC'):
    for n in (card,) + tuple(usa) + tuple(csa):
        s.deck.draw_pile.remove(n)
    s.hands['USA'] = list(usa); s.hands['CSA'] = list(csa); s.hands[actor].insert(0, card)
    s.current_side = actor; s.deck.reserve(actor, card, use); s.validate()


def policy(s, *, complete=True, loc=None):
    def actual_loc(work, side, name, excluded_space=None):
        return {'status': 'supplied', 'path': (name,), 'source': 'Declared explicit controlled-position LOC'}
    def dispatch(view, side):
        return next(d for d in DISPATCHES if d['id'] == side + '-01')
    class DeclaredCrossedBarFacts:
        # A literal controlled-position DUNC input, not a full naval-control
        # algorithm or an implicit default for the actual game runner.
        def crossed_bar_control(self, port, edge): return False
    return ResponsePolicy(MapGraph.load(), loc or actual_loc,
        crossing=lambda *args: True, naval_oracle=DeclaredCrossedBarFacts(),
        local_connectivity_complete=complete, dispatch_provider=dispatch)


def context(actor, card, stage, *, move='m1', spent=0, mode='land', use='OC', **extra):
    return {'window': stage, 'move_id': move, 'movement_mode': mode,
            'activation_card': card, 'activation_use': use, 'movement_spent': spent, **extra}


def seed_rolls(s, values):
    for seed in range(100000):
        rng = random.Random(seed); start = rng.getstate()
        if [rng.randint(1, 6) for _ in values] == list(values):
            s.dice_rng_state = start; return
    raise AssertionError('No declared test dice sequence')


def naval_evasion_position():
    """Controlled 1863 board, real starting SP totals, no earlier-game claim."""
    s = new_1861_state(762, 'campaign'); s.turn = 7
    graph = MapGraph.load(); attach_known_map_properties(s, graph)
    amount = s.spaces['Washington, DC'].infantry['USA']
    s.spaces['Washington, DC'].infantry['USA'] = 0; s.spaces['Washington, DC'].army = None
    s.spaces['Washington, DC'].generals.remove('McDowell')
    s.spaces['Urbanna'].infantry['USA'] = amount
    s.spaces['Urbanna'].army = 'Army of the Potomac'; s.spaces['Urbanna'].generals.append('McDowell')
    s.generals['McDowell']['space'] = 'Urbanna'; s.armies['Army of the Potomac']['space'] = 'Urbanna'
    # Remove Butler's legal interception option to isolate one real evasion
    # roll; his existing infantry remains in Fort Monroe.
    s.spaces['Fort Monroe'].generals.remove('Butler'); s.generals['Butler'].update(status='future', space=None, revealed=False)
    for space in s.spaces.values():
        space.infantry['CSA'] = 0
        for name in list(space.generals):
            if s.generals[name]['side'] == 'CSA':
                space.generals.remove(name); s.generals[name].update(status='future', space=None, revealed=False)
    s.spaces['Richmond'].infantry['CSA'] = 5
    f = put(s, 'CSA', 'Williamsburg', 8, ('Lee', 'Longstreet'), army='Army of Northern Virginia', commander='Lee')
    s.phase = 'strategy'; s.current_side = 'CSA'; initialize_dispatches(s)
    ongoing(s, 'CSA', 17); seed_rolls(s, (1,))
    services = RulesServices(s, graph, local_connectivity_complete=True)
    def dispatch(view, side): return next(d for d in DISPATCHES if d['id'] == side + '-01')
    p = ResponsePolicy(graph, services.supply, crossing=services.crossing,
        naval_oracle=services.naval, local_connectivity_complete=True, dispatch_provider=dispatch,
        naval_retreat_provider=lambda w, who, b, a: naval_retreat_choices(w, graph, who, b, a, services.supply))
    return s, graph, f, services, p


class ResponsePolicyTests(unittest.TestCase):
    def test_real_prebattle_naval_evasion_moves_whole_five_sp_army_without_a_card(self):
        s, graph, f, services, p = naval_evasion_position()
        p.naval_retreat_executor = lambda w, force, b, a, chosen: execute_naval_retreat(w, graph, force, b, a, chosen, services.supply)
        original_deck = s.deck.to_dict(); original_rounds = dict(s.normal_round)
        original_sw = deepcopy(s.sw); original_dispatch = json.dumps(s.dispatch_state, sort_keys=True)
        rng = random.Random(); rng.setstate(s.dice_rng_state); self.assertEqual(rng.randint(1, 6), 1)
        expected_rng = rng.getstate()
        outcome = p(s, f, 'Williamsburg', 'Urbanna', None, context('CSA', 17, 'entry'))
        retreat = next(d for d in outcome['decisions'] if d['action'] == 'retreat_before_battle')
        self.assertTrue(retreat['success']); self.assertEqual(retreat['die'], 1)
        self.assertEqual(retreat['destination'], 'Annapolis')
        self.assertEqual(retreat['naval_execution']['card_payments'], 0)
        self.assertEqual(s.spaces['Annapolis'].infantry['USA'], 5)
        self.assertEqual(s.spaces['Urbanna'].infantry['USA'], 0)
        self.assertEqual(s.generals['McDowell']['space'], 'Annapolis')
        self.assertEqual(s.armies['Army of the Potomac']['space'], 'Annapolis')
        self.assertEqual(s.total_infantry('USA'), 19); self.assertEqual(s.total_infantry('CSA'), 13)
        self.assertEqual(s.dice_rng_state, expected_rng)
        self.assertEqual(s.deck.to_dict(), original_deck); self.assertEqual(s.normal_round, original_rounds)
        self.assertEqual(s.sw, original_sw); self.assertEqual(json.dumps(s.dispatch_state, sort_keys=True), original_dispatch)

    def test_missing_or_failed_naval_evasion_executor_rolls_back_the_real_evasion_die(self):
        for bad in (None, lambda *args: {'destination': 'Annapolis', 'card_payments': 0, 'normal_plays_added': 0}):
            s, graph, f, services, p = naval_evasion_position()
            p.naval_retreat_executor = bad; before = s.canonical_hash()
            with self.assertRaises(RulesBlocked) as got:
                p(s, f, 'Williamsburg', 'Urbanna', None, context('CSA', 17, 'entry'))
            self.assertEqual(got.exception.subsystem, 'naval_retreat')
            self.assertEqual(s.canonical_hash(), before)

    def test_actual_capital_threat_cancels_from_real_held_haversacks(self):
        s = blank()
        force = put(s, 'CSA', 'Chambersburg', 6, ('Lee', 'Longstreet'), army='Army of Northern Virginia', commander='Lee')
        s.capitals['USA'] = 'Harrisburg'
        ongoing(s, 'CSA', 85, usa=(1, 68), csa=(12,), use='EC')
        p = policy(s)
        result = p(s, force, 'Chambersburg', 'Chambersburg', None, context('CSA', 85, 'activation', use='EC'))
        self.assertTrue(result['cancelled'])
        self.assertEqual(s.hands['USA'], [68]); self.assertEqual(s.deck.discard, [1])
        self.assertEqual(s.normal_round, {'USA': 0, 'CSA': 0}); self.assertEqual(s.spaces['Chambersburg'].infantry['CSA'], 6)

    def test_human_hand_identity_and_future_route_do_not_change_response(self):
        s = blank()
        f = put(s, 'CSA', 'Chambersburg', 6, ('Lee',), army='Army of Northern Virginia', commander='Lee')
        s.capitals['USA'] = 'Harrisburg'
        ongoing(s, 'CSA', 85, usa=(1, 68), csa=(12,), use='EC')
        other = s.clone(); other.hands['CSA'].remove(12); other.deck.draw_pile.append(12)
        other.deck.draw_pile.remove(15); other.hands['CSA'].append(15)
        c1 = context('CSA', 85, 'activation', use='EC', plan={'steps': ['future secret direction one']})
        c2 = context('CSA', 85, 'activation', use='EC', plan={'steps': ['future secret direction two']})
        r1 = policy(s)(s, f, 'Chambersburg', 'Chambersburg', None, c1)
        r2 = policy(other)(other, f, 'Chambersburg', 'Chambersburg', None, c2)
        self.assertEqual(r1, r2)

    def test_unknown_local_facts_block_and_leave_payment_and_rng_unchanged(self):
        s = blank()
        f = put(s, 'CSA', 'Chambersburg', 6, ('Lee',), army='Army of Northern Virginia', commander='Lee')
        s.capitals['USA'] = 'Harrisburg'
        ongoing(s, 'CSA', 85, usa=(1,), use='EC')
        before = s.canonical_hash()
        self.assertRaises(RulesBlocked, policy(s, complete=False), s, f, 'Chambersburg', 'Chambersburg', None,
            context('CSA', 85, 'activation', use='EC'))
        self.assertEqual(s.canonical_hash(), before)

    def test_mud_waits_first_mp_and_stops_critical_current_conversion_on_second(self):
        s = blank()
        f = put(s, 'CSA', 'Harrisburg', 6, ('Lee',), army='Army of Northern Virginia', commander='Lee')
        s.objectives['USA'] = {'target': 'Harrisburg', 'plays_remaining': 1}
        ongoing(s, 'CSA', 85, usa=(7,), use='EC')
        p = policy(s)
        first = p(s, f, 'Harrisburg', 'Harrisburg', None, context('CSA', 85, 'before_expenditure', use='EC', announced_action='convert'))
        self.assertNotIn('movement_limit', first); self.assertEqual(s.hands['USA'], [7])
        second = p(s, f, 'Harrisburg', 'Harrisburg', None, context('CSA', 85, 'before_expenditure', spent=1, use='EC', announced_action='convert'))
        self.assertEqual(second['movement_limit'], 1); self.assertEqual(s.hands['USA'], [])

    def test_general_alone_is_not_intercepted(self):
        s = blank()
        f = put(s, 'USA', 'Clarksville, TN', 0, ('Grant',), commander='Grant')
        # Actual5.65 active general-only movement may temporarily lack SPs;
        # retain a friendly fort for stable WorldState while testing its window.
        s.spaces['Washington, DC'].fort = None; s.spaces['Clarksville, TN'].fort = 'USA'
        put(s, 'CSA', 'Franklin, TN', 4, ('J. Johnston',), commander='J. Johnston')
        ongoing(s, 'USA', 17)
        result = policy(s)(s, f, 'Clarksville, TN', 'Nashville', None, context('USA', 17, 'entry'))
        self.assertTrue(result['battle_context']['general_alone_not_interceptible'])
        self.assertEqual(s.spaces['Franklin, TN'].infantry['CSA'], 4)

    def test_successful_actual_interception_relocates_whole_force_once(self):
        s = blank()
        f = put(s, 'USA', 'Clarksville, TN', 6, ('Grant',), army='Army of the Potomac', commander='Grant')
        put(s, 'CSA', 'Franklin, TN', 4, ('J. Johnston',), commander='J. Johnston')
        s.capitals['CSA'] = 'Nashville'
        ongoing(s, 'USA', 17); seed_rolls(s, (1,))
        result = policy(s)(s, f, 'Clarksville, TN', 'Nashville', None, context('USA', 17, 'entry'))
        self.assertTrue(result['battle_context']['intercepted'])
        self.assertEqual(s.spaces['Franklin, TN'].infantry['CSA'], 0)
        self.assertEqual(s.spaces['Nashville'].infantry['CSA'], 4)
        self.assertEqual(s.generals['J. Johnston']['space'], 'Nashville')
        self.assertEqual(s.normal_round, {'USA': 0, 'CSA': 0})

    def test_failed_evasion_does_not_roll_again_at_reentered_window(self):
        s = blank()
        f = put(s, 'USA', 'Clarksville, TN', 6, ('Grant', 'Sherman'), army='Army of the Potomac', commander='Grant')
        put(s, 'CSA', 'Nashville', 4, ('Ewell',), commander='Ewell')
        ongoing(s, 'USA', 17); seed_rolls(s, (6,))
        p = policy(s)
        result = p(s, f, 'Clarksville, TN', 'Nashville', None, context('USA', 17, 'entry'))
        self.assertFalse(result['decisions'][0]['success'])
        rng = s.dice_rng_state
        again = p(s, f, 'Clarksville, TN', 'Nashville', None, context('USA', 17, 'entry'))
        self.assertEqual(again['decisions'], []); self.assertEqual(s.dice_rng_state, rng)

    def test_actual_battle_cards_commit_before_roll_and_only_change_real_hand(self):
        s = blank()
        f = put(s, 'USA', 'Clarksville, TN', 6, ('Grant', 'Sherman'), army='Army of the Potomac', commander='Grant')
        put(s, 'CSA', 'Nashville', 4, ('J. Johnston',), commander='J. Johnston')
        s.spaces['Richmond'].fort = None; s.spaces['Nashville'].fort = 'CSA'
        ongoing(s, 'USA', 17, usa=(130,), csa=(28,))
        rng = s.dice_rng_state
        result = policy(s)(s, f, 'Clarksville, TN', 'Nashville', None, context('USA', 17, 'battle_start'))
        effects = result['battle_context']['responses']
        self.assertEqual({e.card_number for e in effects}, {28, 130})
        self.assertEqual(s.deck.removed, [130]); self.assertEqual(s.deck.discard, [28]); self.assertEqual(s.deck.draws, 1)
        self.assertEqual(s.dice_rng_state, rng); self.assertEqual(s.normal_round, {'USA': 0, 'CSA': 0})

    def test_card105_against_a_zero_rated_commander_now_resolves(self):
        # The #105 rating floor is a settled ruling, so both battle-start
        # responses are paid and applied instead of stopping the battle.
        s = blank()
        f = put(s, 'USA', 'Clarksville, TN', 6, ('McDowell',), army='Army of the Potomac', commander='McDowell', cavalry=('Pleasonton',))
        put(s, 'CSA', 'Nashville', 4, ('J. Johnston',), commander='J. Johnston')
        s.spaces['Richmond'].fort = None; s.spaces['Nashville'].fort = 'CSA'
        ongoing(s, 'USA', 17, usa=(130,), csa=(105,))
        result = policy(s)(s, f, 'Clarksville, TN', 'Nashville', None, context('USA', 17, 'battle_start'))
        self.assertEqual({e.card_number for e in result['battle_context']['responses']}, {105, 130})

    def test_actual_foote_bonus_at_amphibious_cap_avoids_needless_siege_payment(self):
        s = blank()
        f = put(s, 'USA', 'Fort Monroe', 2)
        put(s, 'CSA', 'Fort Fisher', 1)
        s.spaces['Fort Monroe'].coastal_fort = True; s.spaces['Fort Fisher'].coastal_fort = True
        s.amphibious = 3
        ongoing(s, 'USA', 57, usa=(130,), use='EC')
        # Public Foote+2 plus track3 minus Confederate fort2 already reaches
        # the3-point amphibious cap. Suppressing that fort changes no CRT row.
        ctx = context('USA', 57, 'battle_start', mode='naval', use='EC', plan={'assault_bonus': 2})
        rng = s.dice_rng_state
        result = policy(s)(s, f, 'Fort Monroe', 'Fort Fisher', None, ctx)
        self.assertEqual(result['battle_context']['responses'], ())
        self.assertEqual(s.hands['USA'], [130]); self.assertEqual(s.deck.removed, [])
        self.assertEqual(s.deck.draws, 0); self.assertEqual(s.dice_rng_state, rng)

    def test_after_real_battle_higher_p_join_removes_automatic_retreat(self):
        s = blank()
        f = put(s, 'USA', 'Clarksville, TN', 6, ('Grant', 'Sherman', 'Thomas'), army='Army of the Potomac', commander='Grant', elite=1)
        put(s, 'CSA', 'Nashville', 4, ('Ewell',), commander='Ewell')
        put(s, 'CSA', 'Murfreesboro', 1, ('J. Johnston',), commander='J. Johnston')
        ongoing(s, 'USA', 17); seed_rolls(s, (1, 1, 4, 4))
        p = policy(s); ctx = context('USA', 17, 'battle_start')
        # This call records actual prebattle political ceiling1 for Ewell.
        cards = p(s, f, 'Clarksville, TN', 'Nashville', None, ctx)
        def retreat(work, side, place, origin):
            return RetreatChoices(side, place, origin, work.canonical_hash(),
                (RetreatCandidate('Murfreesboro', 'independent-source-road', priority=1, chooser=side),))
        result = resolve_land_battle(s, f, 'Clarksville, TN', 'Nashville',
            {'loc': p.loc, 'responses': cards['battle_context']['responses'], 'retreat_provider': retreat})
        self.assertEqual(result['details']['winner'], 'USA')
        self.assertEqual(s.generals['Ewell']['space'], 'Murfreesboro')
        p.after_battle(s, result, ctx)
        latest = next(r for r in reversed(s.logs) if r.get('kind') == 'response_move_state')
        self.assertEqual(latest['reaction']['battles_lost']['CSA:Murfreesboro'], 1)
        self.assertFalse(latest['reaction']['successful_interception'])
        from src.simulation.responses import MoveReactionState
        history = MoveReactionState(**latest['reaction'])
        self.assertFalse(history.has_automatic_retreat('CSA:Murfreesboro', 8))


if __name__ == '__main__':
    unittest.main()
