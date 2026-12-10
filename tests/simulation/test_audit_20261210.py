"""Regression tests for the December 10, 2026 rules audit findings."""
import unittest

from src.simulation.graph import MapGraph
from src.simulation.runner import attach_known_map_properties
from src.simulation.state import new_1861_state

GRAPH = MapGraph.load()


def campaign(seed=1):
    s = new_1861_state(seed, "campaign")
    attach_known_map_properties(s, GRAPH)
    return s


def destroy_all_resources(s, leave=None):
    for name, x in s.spaces.items():
        if x.resource_value and name != leave:
            x.resource_destroyed = True
            if name not in s.destroyed_resources:
                s.destroyed_resources.append(name)


class ResourceVictory1722(unittest.TestCase):
    def test_political_step_scores_17_22_when_every_resource_is_destroyed(self):
        from src.simulation.phases import _checkpoint
        s = campaign(); s.turn = 9; s.sw["CSA"]["value"] = 60
        destroy_all_resources(s)
        _checkpoint(s, "political_pc")
        self.assertTrue(s.game_over)
        self.assertEqual((s.result["winner"], s.result["rule"]), ("USA", "17.22"))
        s.validate_terminal()

    def test_one_surviving_resource_is_no_victory(self):
        from src.simulation.phases import _checkpoint
        s = campaign(); s.turn = 9
        survivor = next(n for n, x in s.spaces.items() if x.resource_value)
        destroy_all_resources(s, leave=survivor)
        _checkpoint(s, "political_pc")
        self.assertFalse(s.game_over)

    def test_17_22_is_instant_after_a_movement_effect(self):
        from src.simulation.military import _checkpoint
        s = campaign(); s.turn = 9
        destroy_all_resources(s)
        _checkpoint(s)
        self.assertEqual((s.result["winner"], s.result["rule"]), ("USA", "17.22"))

    def test_17_22_needs_the_campaign(self):
        from src.simulation.phases import _checkpoint
        s = new_1861_state(1)
        attach_known_map_properties(s, GRAPH)
        destroy_all_resources(s)
        _checkpoint(s, "political_pc")
        self.assertFalse(s.game_over)


if __name__ == "__main__":
    unittest.main()


# ---- strategy-card events (audit lane 4) -----------------------------------
from src.simulation import autoplay as A
from src.simulation.board_events import play_board_event
from src.simulation.controller import DISPATCHES, policy_view
from src.simulation.planner import generate_proposals
from src.simulation.services import RulesServices
from src.simulation.turns import TurnDriver


def holding(number, side, seed=13001):
    s = new_1861_state(seed, "campaign")
    for name, node in GRAPH.nodes.items():
        s.spaces[name].resource_value = node["properties"]["resource_value"]
    s.deck.draw_pile.remove(number); s.hands[side].append(number)
    s.phase = "strategy"; s.current_side = side
    A.initialize_dispatches(s)
    s.validate()
    return s


def event_assessments(s, number):
    side = s.current_side
    dispatch = DISPATCHES[A.prepare_normal_dispatch(s)]
    sv = A.AutoServices(s, GRAPH, mode="strict", campaign_selector=A.AutoCampaignSelector(GRAPH, dispatch, "strict"))
    sv.enable_responses()
    view = policy_view(s, side)
    props = [p for p in generate_proposals(view, GRAPH, dispatch, sv) if p.card_number == number and p.use == "EC"]
    return [(p, sv.assess(view, dispatch, p)) for p in props], sv


def ctx(s):
    return RulesServices(s, GRAPH, local_connectivity_complete=True).event_context()


class EventsTheBotsCanPlay(unittest.TestCase):
    CASES = [
        (5, "CSA", None), (5, "USA", None), (20, "CSA", "big"), (31, "USA", None), (39, "CSA", "big"),
        (65, "CSA", "big"), (13, "CSA", ("USA", ("Rolla", "Ironton"))),
        (42, "CSA", ("USA", ("Louisville", "Frankfort", "Lexington, KY"))),
        (42, "USA", ("CSA", ("Bowling Green", "Paducah"))),
        (24, "CSA", None), (109, "CSA", None), (113, "USA", None),
        (26, "USA", None), (123, "USA", None), (2, "CSA", None),
    ]

    def test_each_event_has_a_legal_bot_proposal(self):
        for number, side, setup in self.CASES:
            with self.subTest(card=number, side=side):
                s = holding(number, side)
                if setup == "big":
                    s.spaces["Washington, DC"].infantry["USA"] = 9; s.spaces["Pittsburgh"].infantry["USA"] = 4
                elif setup:
                    owner, names = setup
                    for n in names:
                        s.spaces[n].pc = owner
                s.validate()
                rows, _sv = event_assessments(s, number)
                self.assertTrue(any(a.legal is True for _p, a in rows), [a.reason for _p, a in rows])

    def test_sw_only_branches_execute(self):
        for number, side, delta in ((26, "USA", ("CSA", -2)), (123, "USA", ("USA", 1)), (2, "CSA", ("USA", -2))):
            with self.subTest(card=number):
                s = holding(number, side)
                rows, sv = event_assessments(s, number)
                p = next(p for p, a in rows if a.legal is True and (number != 2 or p.payload.get("choices", {}).get("branch") == "sw"))
                from src.phase_math import StrategicWill, apply_gain, apply_loss
                side_hit, amount = delta
                old = StrategicWill(**s.sw[side_hit])
                expected = apply_gain(old, amount) if amount > 0 else apply_loss(old, -amount)   # 12.4 included
                sv.execute(p)
                self.assertEqual(s.sw[side_hit]["value"], expected.value)
                self.assertNotIn(number, s.hands[side])


class BallsBluffTakesInfantryOnly(unittest.TestCase):
    def _state(self):
        s = holding(73, "CSA")
        for n in ("Harpers Ferry", "Winchester, VA"):
            for side in ("USA", "CSA"):
                s.spaces[n].infantry[side] = 0
        s.spaces["Winchester, VA"].infantry["CSA"] = 1
        g = next(n for n, x in sorted(s.generals.items()) if x["side"] == "USA" and x["cavalry"] and x.get("space") is None)
        s.generals[g].update(status="map", space="Harpers Ferry", revealed=True)
        s.spaces["Harpers Ferry"].generals.append(g); s.spaces["Harpers Ferry"].cavalry.append(g)
        s.cavalry[g] = {"side": "USA", "space": "Harpers Ferry", "general": g, "sp": 1}
        s.validate()
        return s, g

    def test_a_lone_cavalry_brigade_is_not_a_target(self):
        # 4.24: SP-removal events take infantry, not cavalry.
        s, g = self._state()
        with self.assertRaises(ValueError):
            play_board_event(TurnDriver(s), "CSA", 73, {"target": "Harpers Ferry"}, ctx(s))
        self.assertIn(g, s.cavalry)

    def test_infantry_beside_the_brigade_is_taken_instead(self):
        s, g = self._state()
        s.spaces["Harpers Ferry"].infantry["USA"] = 2; s.validate()
        play_board_event(TurnDriver(s), "CSA", 73, {"target": "Harpers Ferry"}, ctx(s))
        self.assertEqual(s.spaces["Harpers Ferry"].infantry["USA"], 1)
        self.assertIn(g, s.cavalry)


class CoastalFortLimit683(unittest.TestCase):
    def test_a_second_confederate_sp_cannot_enter_a_coastal_fort(self):
        from src.simulation.naval_actions import prepare_naval_move
        s = holding(4, "CSA")
        for n in ("Mobile", "Fort Morgan"):
            s.spaces[n].infantry = {"USA": 0, "CSA": 0}
        s.spaces["Mobile"].infantry["CSA"] = 2; s.spaces["Fort Morgan"].infantry["CSA"] = 1
        s.validate()
        with self.assertRaisesRegex(ValueError, "6.83"):
            prepare_naval_move(s, GRAPH, "CSA", 4, "Mobile", "Fort Morgan", 1)


def clear(s, name):
    sp = s.spaces[name]
    sp.infantry = {"USA": 0, "CSA": 0}
    for c in list(sp.cavalry):
        sp.cavalry.remove(c); del s.cavalry[c]
    for g in list(sp.generals):
        sp.generals.remove(g); s.generals[g].update(status="future", space=None)
    if sp.army:
        del s.armies[sp.army]; sp.army = None


def brigade(s, side, space):
    g = next(n for n, x in sorted(s.generals.items()) if x["side"] == side and x["cavalry"] and x.get("space") is None)
    s.generals[g].update(status="map", space=space, revealed=True)
    s.spaces[space].generals.append(g); s.spaces[space].cavalry.append(g)
    s.cavalry[g] = {"side": side, "space": space, "general": g, "sp": 1}
    return g


class WilsonsRaidTakesTheCoastalFort(unittest.TestCase):
    def test_port_and_its_ungarrisoned_fort_turn_union(self):
        # 6.84; 11.3D names Wilson's Raid as able to take a coastal fort this way.
        s = holding(111, "USA"); b = brigade(s, "USA", "Pollard"); clear(s, "Mobile"); clear(s, "Fort Morgan")
        s.spaces["Pollard"].pc = "USA"; s.validate()
        play_board_event(TurnDriver(s), "USA", 111, {"brigade": b, "targets": ["Mobile"]}, ctx(s))
        self.assertEqual((s.spaces["Mobile"].control, s.spaces["Fort Morgan"].control), ("USA", "USA"))

    def test_a_garrisoned_fort_holds(self):
        s = holding(111, "USA"); b = brigade(s, "USA", "Pollard"); clear(s, "Mobile"); clear(s, "Fort Morgan")
        s.spaces["Fort Morgan"].infantry["CSA"] = 1
        s.spaces["Pollard"].pc = "USA"; s.validate()
        play_board_event(TurnDriver(s), "USA", 111, {"brigade": b, "targets": ["Mobile"]}, ctx(s))
        self.assertEqual((s.spaces["Mobile"].control, s.spaces["Fort Morgan"].control), ("USA", "CSA"))


class CrisisInTheWestKeepsRichmondDefended(unittest.TestCase):
    def test_the_army_in_richmond_stays(self):
        s = holding(122, "USA"); clear(s, "Manassas"); clear(s, "Richmond"); s.spaces["Richmond"].fort = "CSA"
        for name, space, sp in (("Army of Northern Virginia", "Manassas", 8), ("Army of the Peninsula", "Richmond", 5)):
            g = next(n for n, x in sorted(s.generals.items()) if x["side"] == "CSA" and not x["cavalry"] and x.get("space") is None)
            s.generals[g].update(status="map", space=space, revealed=True); s.spaces[space].generals.append(g)
            s.spaces[space].infantry["CSA"] = sp; s.spaces[space].army = name
            s.armies[name] = {"side": "CSA", "space": space, "commander": g, "subordinates": [], "cavalry": [], "elite": 0}
        s.validate()
        play_board_event(TurnDriver(s), "USA", 122, {}, ctx(s))
        self.assertEqual(s.armies["Army of the Peninsula"]["space"], "Richmond")
        self.assertNotEqual(s.armies["Army of Northern Virginia"]["space"], "Manassas")


class ConcentrationSpace451(unittest.TestCase):
    def test_the_concentration_space_must_be_in_an_original_confederate_state(self):
        from src.simulation.events_moves import _transfer
        s = holding(103, "USA"); s.turn = 6
        clear(s, "Washington, DC"); clear(s, "Baltimore")
        g = next(n for n, x in sorted(s.generals.items()) if x["side"] == "USA" and not x["cavalry"] and x.get("space") is None)
        s.generals[g].update(status="map", space="Washington, DC", revealed=True); s.spaces["Washington, DC"].generals.append(g)
        s.spaces["Washington, DC"].infantry["USA"] = 1; s.spaces["Baltimore"].infantry["USA"] = 3
        with self.assertRaisesRegex(ValueError, "4.51"):
            _transfer(s, GRAPH, "USA", 103, g, [("Baltimore", 2)], None, {})


class RedRiverConversions(unittest.TestCase):
    def test_union_sp_on_or_next_to_grand_ecore_converts_those_spaces(self):
        from src.simulation.turns import red_river_consequence, red_river_area
        s = campaign()
        for n in red_river_area():
            s.spaces[n].infantry = {"USA": 0, "CSA": 0}
        s.spaces["Grand Ecore"].infantry["USA"] = 1
        sw = s.sw["USA"]["value"]
        r = red_river_consequence(s)
        self.assertEqual(r["converted"], ["Grand Ecore"])
        self.assertEqual(s.spaces["Grand Ecore"].control, "USA")
        self.assertEqual(s.sw["USA"]["value"], sw)

    def test_no_union_sp_costs_five_sw_and_converts_nothing(self):
        from src.simulation.turns import red_river_consequence, red_river_area
        s = campaign()
        for n in red_river_area():
            s.spaces[n].infantry = {"USA": 0, "CSA": 0}
        r = red_river_consequence(s)
        self.assertEqual(r["converted"], [])
        self.assertEqual(r["sw_transactions"][0]["base"], -5)


# ---- engine gaps closed after the audit (E13) -------------------------------
class EngineGapsClosed(unittest.TestCase):
    def test_a_corps_taking_an_armys_last_sp_eliminates_it(self):
        # 5.36: the Army is eliminated at once, 12.7 SW is paid and the generals
        # left behind return next turn.
        from tests.simulation.test_military import position, army, move, isolated_passage
        from src.simulation.military import prepare_military_move, play_prepared_military_move
        s = position()
        low, high = "Sherman", "Butler"   # Butler (political 8) is second in command
        army(s, "Army of the Potomac", "Washington, DC", "McDowell", 3, (high, low))
        sw = s.sw["USA"]["value"]
        p = prepare_military_move(s, GRAPH, "USA", 9, kind="CORPS", commander=low, infantry=3,
                                  steps=(move("Washington, DC", "Frederick"),))
        r = play_prepared_military_move(TurnDriver(s), GRAPH, p, response=isolated_passage)
        self.assertNotIn("Army of the Potomac", s.armies)
        self.assertEqual(s.spaces["Frederick"].infantry["USA"], 3)
        self.assertEqual(s.generals["McDowell"]["status"], "returning")
        self.assertEqual(sum(t["base"] for t in r.details["sw_transactions"] if t["side"] == "USA"), -10)
        self.assertLess(s.sw["USA"]["value"], sw)
        s.validate()

    def test_a_naval_corps_taking_an_armys_last_sp_eliminates_it(self):
        from tests.simulation.test_naval_actions import fixture, quiet
        from src.simulation.naval_actions import prepare_naval_move, play_prepared_naval_move
        s, driver, graph = fixture()
        dc = s.spaces["Washington, DC"]
        dc.infantry["USA"] = 2
        g = next(n for n, x in sorted(s.generals.items()) if x["side"] == "USA" and not x["cavalry"] and x.get("space") is None
                 and (x["political"] or 0) < (s.generals["McDowell"]["political"] or 0))
        s.generals[g].update(status="map", space="Washington, DC", revealed=True); dc.generals.append(g)
        second = next(n for n, x in sorted(s.generals.items()) if x["side"] == "USA" and not x["cavalry"] and x.get("space") is None
                      and (x["political"] or 0) >= (s.generals[g]["political"] or 0))
        s.generals[second].update(status="map", space="Washington, DC", revealed=True); dc.generals.append(second)
        s.armies["Army of the Potomac"]["subordinates"] = [n for n in dc.generals if n != "McDowell"]
        s.validate()
        plan = prepare_naval_move(s, graph, "USA", 12, "Washington, DC", "Annapolis", 2, general=g)
        play_prepared_naval_move(driver, graph, plan, response=quiet)
        self.assertNotIn("Army of the Potomac", s.armies)
        self.assertEqual(s.spaces["Annapolis"].infantry["USA"] >= 2, True)
        self.assertEqual(s.generals["McDowell"]["status"], "returning")
        s.validate()

    def test_an_intercepted_confederate_river_move_is_fought_as_an_amphibious_assault(self):
        # 6.52 (ruling 29): no amphibious DRM for either side; a failed force
        # goes back to its origin.
        from tests.simulation.test_battle import clear_board, put, supply_context, roll_seed
        from src.simulation.battle import resolve_land_battle
        import random
        s = clear_board()
        a = put(s, "CSA", "Dover, TN", 1, ("Bragg",))
        put(s, "USA", "Nashville", 4, ("Thomas",))
        s.current_side = "CSA"; s.validate()
        s.dice_rng_state = random.Random(roll_seed(1, 6)).getstate()
        r = resolve_land_battle(s, a, "Dover, TN", "Nashville", supply_context(s, naval=True, intercepted=True))
        drm = r["details"]["drm"]
        self.assertEqual(drm["CSA"]["parts"].get("amphibious", 0), 0)
        self.assertEqual(drm["USA"]["parts"].get("amphibious", 0), 0)
        self.assertEqual(drm["USA"]["parts"]["interception"], 2)
        self.assertEqual(r["details"]["outcome"]["battle_winner"], "defender")
        self.assertEqual(s.spaces["Nashville"].infantry["CSA"], 0)

    def test_a_cavalry_only_army_removes_but_never_places_pcs(self):
        # Q&A 1/2013 and 5.26.
        from tests.simulation.test_military import position, cavalry
        from src.simulation.military import prepare_military_move, MilitaryStep
        from tests.simulation.test_military import general
        s = position(side="CSA", card=4)
        general(s, "Lee", "Frankfort"); cavalry(s, "Stuart", "Frankfort"); cavalry(s, "Morgan", "Frankfort")
        s.spaces["Frankfort"].army = "Army of Northern Virginia"
        s.armies["Army of Northern Virginia"] = {"side": "CSA", "space": "Frankfort", "commander": "Lee",
                                                 "subordinates": ["Stuart", "Morgan"], "cavalry": ["Stuart", "Morgan"], "elite": 0}
        s.spaces["Frankfort"].pc = "USA"
        s.validate()
        prepare_military_move(s, GRAPH, "CSA", 4, kind="ARMY", commander="Lee",
                              infantry=0, cavalry=("Stuart", "Morgan"), steps=(MilitaryStep("remove_pc"),))
        with self.assertRaises(ValueError):
            prepare_military_move(s, GRAPH, "CSA", 4, kind="ARMY", commander="Lee",
                                  infantry=0, cavalry=("Stuart", "Morgan"), steps=(MilitaryStep("convert"),))

    def test_a_naval_retreat_onto_another_army_merges_them(self):
        from tests.simulation.test_naval_retreat import position as nr_position, move_starting_army, actual_loc, G as NG
        from src.simulation.naval_retreat import naval_retreat_choices, execute_naval_retreat
        s = nr_position(); f = move_starting_army(s, infantry=4)
        g = next(n for n, x in sorted(s.generals.items()) if x["side"] == "USA" and not x["cavalry"] and x.get("space") is None)
        s.generals[g].update(status="map", space="Annapolis", revealed=True); s.spaces["Annapolis"].generals.append(g)
        s.spaces["Annapolis"].infantry["USA"] = 5; s.spaces["Annapolis"].army = "Army of the Tennessee"
        s.armies["Army of the Tennessee"] = {"side": "USA", "space": "Annapolis", "commander": g, "subordinates": [], "cavalry": [], "elite": 0}
        s.validate()
        choices = naval_retreat_choices(s, NG, "USA", "Urbanna", "Williamsburg", actual_loc)
        target = next(c for c in choices.candidates if c.destination == "Annapolis")
        execute_naval_retreat(s, NG, f, "Urbanna", "Williamsburg", target, actual_loc)
        self.assertEqual(sum(1 for a in s.armies.values() if a["space"] == "Annapolis"), 1)
        self.assertEqual(s.spaces["Annapolis"].infantry["USA"], 9)


class CampaignMergerConvertsBrigade(unittest.TestCase):
    """5.24 inside a Campaign: the removed Army's Brigade SP becomes infantry
    (ruling 5), and the Campaign ledger accounts for it (seed 202, 0.15.2)."""

    def setUp(self):
        from tests.simulation.test_campaign_live import fixture, put, move, payload
        s = fixture()
        # Arriving: Banks (political 5) with Stoneman's Brigade; stationary:
        # McDowell (6). The arriving Army is the one removed.
        put(s, 'Banks', 'Washington, DC', 2, army='Army of the Potomac', cavalry=('Stoneman',))
        put(s, 'McDowell', 'Frederick', 3, army='Army of the Tennessee')
        s.validate()
        self.s = s
        self.first = payload('Banks', 2, move('Washington, DC', 'Frederick'), kind='ARMY',
                             army='Army of the Potomac', cavalry=('Stoneman',))

    def test_merger_in_a_campaign_completes_and_keeps_the_brigade_sp_as_infantry(self):
        from tests.simulation.test_campaign_live import play, select_sequence
        s = self.s
        r = play(s, select_sequence([self.first, {'stop': True, 'reason': 'test: one activation'}]))
        self.assertEqual(list(s.armies), ['Army of the Tennessee'])
        self.assertNotIn('Stoneman', s.cavalry)
        self.assertEqual(s.spaces['Frederick'].infantry['USA'], 6)
        self.assertEqual(s.total_infantry('USA'), 6)
        entry = next(x for x in s.army_return_track if x['name'] == 'Army of the Potomac')
        self.assertEqual((entry['space'], entry['brigade_sp_to_infantry']), ('Frederick', 1))
        ledger = r.details['campaign_ledger']
        frederick = [t for t, at in ledger['infantry_positions'].items() if at == 'Frederick']
        self.assertEqual(len(frederick), 6)
        self.assertEqual(len([t for t in frederick if t in ledger['used_components']]), 3)

    def test_merger_removing_the_stationary_army_converts_its_brigade(self):
        from tests.simulation.test_campaign_live import fixture, put, move, payload, play, select_sequence
        s = fixture()
        put(s, 'McDowell', 'Washington, DC', 2, army='Army of the Potomac')
        put(s, 'Banks', 'Frederick', 3, army='Army of the Tennessee', cavalry=('Stoneman',))
        s.validate()
        first = payload('McDowell', 2, move('Washington, DC', 'Frederick'), kind='ARMY', army='Army of the Potomac')
        play(s, select_sequence([first, {'stop': True, 'reason': 'test: one activation'}]))
        self.assertEqual(list(s.armies), ['Army of the Potomac'])
        self.assertEqual(s.spaces['Frederick'].infantry['USA'], 6)


class CampaignPlannerNoVoluntaryMerger(unittest.TestCase):
    """Force Procedure E.5 holds for Campaign activations too (seed 202)."""

    def test_campaign_selector_never_ends_an_army_on_another_friendly_army(self):
        # Before 0.15.3, under every Union Dispatch, the selector marched the
        # Army of the Potomac onto the threatened Army at Frederick (15 SW).
        from tests.simulation.test_campaign_live import fixture, put, play
        from src.simulation.controller import DISPATCHES
        merged = []
        for name, dispatch in sorted(DISPATCHES.items()):
            if dispatch['side'] != 'USA':
                continue
            s = fixture()
            put(s, 'Banks', 'Baltimore', 4, army='Army of the Potomac')
            put(s, 'McDowell', 'Frederick', 3, army='Army of the Tennessee')
            put(s, 'Butler', 'Washington, DC', 4)
            put(s, 'Beauregard', 'Harpers Ferry', 6)
            s.validate()
            play(s, A.AutoCampaignSelector(GRAPH, dispatch, 'strict'))
            if s.army_return_track:
                merged.append(name)
        self.assertEqual(merged, [])
