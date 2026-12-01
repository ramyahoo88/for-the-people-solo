"""Source-based reinforcement examples and adversarial accounting boundaries."""
import json
from pathlib import Path
import random
import unittest

from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver, SupplyResult
from src.simulation.runner import attach_known_map_properties
from src.simulation.turns import TurnDriver
from src.simulation.reinforcements import (
    GENERAL_SCHEDULE, StrategicTransfer, north_edge_connection, blockade_port_open,
    resolve_infantry_arrivals, resolve_strategic_movement, strategic_route,
    resolve_general_arrivals, resolve_general_reveal, register_reinforcements,
    _mississippi,
)


class ExampleSea:
    """Two source-named10.23 routes, not a universal naval-control oracle."""
    def __init__(self, state=None, graph=None):
        pass

    def assess_route(self, side, origin, destination, **kwargs):
        approved = side == "USA" and (origin, destination) in {
            ("Washington, DC", "Fort Monroe"), ("Washington, DC", "Cairo")}
        return {"status": "allowed" if approved else "unknown", "path": (origin, destination),
                "running_guns": False}


class ReinforcementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = MapGraph.load()

    def state(self, side="USA", step="A", turn=2, seed=1):
        s = new_1861_state(seed)
        attach_known_map_properties(s, self.graph)
        s.turn = turn
        s.phase = f"reinforcement_{step}_{side}"
        return s

    def loc(self, state, side, name):
        return SupplyResolver(state, self.graph, event117_active=False).loc(side, name)

    def official_loc(self, state, side, name):
        # The printedp6 Summer placement expressly witnesses this exact named
        # Fayetteville arrival. Its later unknown naval-source topology is not
        # replaced by an all-in-supply provider for other places.
        if side == "CSA" and name in {"Fayetteville, AR", "Fort Morgan"} and state.turn == 2:
            return SupplyResult("supplied", (name,), name, "Printed2024p6 exact Summer arrival witness")
        return self.loc(state, side, name)

    def test_washington_eight_requires_north_rail_proof(self):
        s = self.state()
        proof = north_edge_connection(s, self.graph, "Washington, DC", rail_only=True)
        self.assertEqual(proof.status, "allowed")
        self.assertEqual(proof.path[0], "Washington, DC")
        self.assertIn(proof.path[-1], {"Pittsburgh", "Harrisburg", "Philadelphia", "Trenton"})

    def test_summer_official_union_eighteen_arrivals(self):
        s = self.state()
        r = resolve_infantry_arrivals(s, self.graph, "USA", self.loc, choices={"allocations": {
            "EAST": (("Washington, DC", 8),), "CENTRAL": (("Cincinnati", 6),), "WEST": (("St. Louis", 4),)}})
        self.assertEqual(s.total_infantry("USA"), 37)
        self.assertEqual(r.details["base"], {"EAST": 8, "CENTRAL": 6, "WEST": 4})
        self.assertEqual((s.spaces["Washington, DC"].infantry["USA"], s.spaces["Cincinnati"].infantry["USA"],
                          s.spaces["St. Louis"].infantry["USA"]), (13, 7, 6))

    def test_actual_regional_destination_rejected_atomically(self):
        s = self.state(); before = s.canonical_hash()
        with self.assertRaises(ValueError):
            resolve_infantry_arrivals(s, self.graph, "USA", self.loc,
                                     choices={"allocations": {"CENTRAL": (("Fort Monroe", 6),)}})
        self.assertEqual(before, s.canonical_hash())

    def test_optional_unplaced_available_arrivals_rejected(self):
        s = self.state(); before = s.canonical_hash()
        with self.assertRaises(ValueError):
            resolve_infantry_arrivals(s, self.graph, "USA", self.loc,
                                     choices={"allocations": {"WEST": (("Cairo", 3),)}})
        self.assertEqual(before, s.canonical_hash())

    def test_confederate_control_of_both_pennsylvania_capitals_penalizes_twice(self):
        s = self.state(); s.spaces["Philadelphia"].infantry["USA"] = 0
        s.spaces["Harrisburg"].pc = "CSA"; s.spaces["Philadelphia"].pc = "CSA"
        s.foreign_intervention = True
        # Both eastern railroad exits being hostile can also cut Washington's
        # railway. Make its loss explicit so the actual eastern entitlement4
        # is known without pretending a partial search proves a negative LOC.
        s.spaces["Washington, DC"].infantry["USA"] = 0
        s.spaces["Washington, DC"].generals.clear(); s.spaces["Washington, DC"].army = None
        s.armies.clear(); s.generals["McDowell"].update(status="returning", space=None, return_turn=3)
        s.spaces["Washington, DC"].pc = "CSA"
        before = s.total_infantry("USA")
        r = resolve_infantry_arrivals(s, self.graph, "USA", self.loc)
        self.assertEqual(s.total_infantry("USA") - before, 10)
        self.assertEqual(set(r.details["controlled_union_capitals"]), {"Harrisburg", "Philadelphia"})
        self.assertEqual(sum(r.details["reductions"].values()), 4)

    def test_held_washington_cut_from_the_north_gets_four_eastern_arrivals(self):
        # The transcribed map is certified complete, so a full search with no
        # northern rail path is a negative proof (10.31): East gets 4, not 8.
        s = self.state()
        for name in ("Baltimore", "Frederick", "Manassas"):
            s.spaces[name].pc = "CSA"
        s.spaces["Frederick"].infantry["USA"] = 0
        r = resolve_infantry_arrivals(s, self.graph, "USA", self.loc)
        self.assertEqual(r.details["base"]["EAST"], 4)

    def test_lost_washington_uses_actual_four_eastern_arrivals(self):
        s = self.state()
        s.spaces["Washington, DC"].infantry["USA"] = 0
        s.spaces["Washington, DC"].generals.clear(); s.spaces["Washington, DC"].army = None
        s.armies.clear(); s.generals["McDowell"].update(status="returning", space=None, return_turn=3)
        s.spaces["Washington, DC"].pc = "CSA"
        r = resolve_infantry_arrivals(s, self.graph, "USA", self.loc)
        self.assertEqual(r.details["base"]["EAST"], 4)
        self.assertEqual(sum(p["infantry"] for p in r.details["placements"] if p["region"] == "EAST"), 4)
        self.assertTrue(all(s.spaces[p["space"]].state in {"Pennsylvania", "New Jersey", "Delaware"}
                            for p in r.details["placements"] if p["region"] == "EAST"))

    def test_fall1861_has_no_ordinary_step_a(self):
        s = self.state(turn=3)
        with self.assertRaises(ValueError):
            resolve_infantry_arrivals(s, self.graph, "USA", self.loc)

    def test_summer_official_csa_nine_plus_three_and_real_failure_sw(self):
        s = self.state("CSA")
        # Official Spring ledger has12CSA infantry and blockade1. Its four
        # listed dice are1(North),2(South),6(East),3(West). A fixed searched
        # test stream reproduces this vector; it is never policy input.
        for n in range(100000):
            rng = random.Random(n)
            if [rng.randint(1, 6) for _ in range(4)] == [1, 2, 6, 3]:
                seed = n; break
        s.dice_rng_state = random.Random(seed).getstate()
        s.blockade = 1
        s.sw["CSA"] = {"value": 101, "direction": "+"}
        s.spaces["Manassas"].infantry["CSA"] -= 1
        choices = {"states": ("Nashville", "Fayetteville, AR", "Pensacola", "Wilmington, NC", "Manassas",
                              "Charleston, SC", "Monroe", "Fort Morgan", "Atlanta"),
                   "blockade": {"South Atlantic": "Savannah", "East Gulf": "Mobile", "West Gulf": "New Orleans"}}
        r = resolve_infantry_arrivals(s, self.graph, "CSA", self.official_loc, choices=choices)
        self.assertEqual(s.total_infantry("CSA"), 24)
        self.assertEqual([p["die"] for p in r.details["blockade"]], [1, 2, 6, 3])
        self.assertEqual(s.sw["CSA"], {"value": 96, "direction": "-"})
        self.assertEqual(len([p for p in r.details["placements"] if p["source"] == "original_state"]), 9)

    def test_csa_one_per_original_state_and_pro_union_not_available(self):
        s = self.state("CSA"); before = s.canonical_hash()
        for bad in [("Nashville", "Memphis"), ("Knoxville",)]:
            with self.assertRaises((ValueError, RulesBlocked)):
                resolve_infantry_arrivals(s, self.graph, "CSA", self.loc, choices={"states": bad})
            self.assertEqual(before, s.canonical_hash())

    def test_blockade_ports_need_actual_coastal_guard_and_another_resource(self):
        s = self.state("CSA")
        self.assertFalse(blockade_port_open(s, self.graph, "Norfolk"))
        self.assertFalse(blockade_port_open(s, self.graph, "Pensacola"))
        self.assertTrue(blockade_port_open(s, self.graph, "Wilmington, NC"))
        self.assertFalse(blockade_port_open(s, self.graph, "St. Marks"))
        s.spaces["Fort Fisher"].pc = "USA"
        self.assertFalse(blockade_port_open(s, self.graph, "Wilmington, NC"))

    def test_closed_zone_pays_two_without_die(self):
        s = self.state("CSA"); s.blockade = 0
        for n in ("Norfolk", "Morehead City", "Wilmington, NC"):
            s.spaces[n].pc = "USA"
        r = resolve_infantry_arrivals(s, self.graph, "CSA", self.loc)
        self.assertIsNone(r.details["blockade"][0]["die"])
        self.assertFalse(r.details["blockade"][0]["success"])
        self.assertEqual(s.sw["CSA"], {"value": 95, "direction": "-"})

    def test_controlled_border_extra_sp_has_explicit_loc_exception(self):
        s = self.state("CSA"); s.state_control["Missouri"] = "CSA"; s.border_first_control["Missouri"] = "CSA"
        s.spaces["Jefferson City"].pc = "CSA"
        def without_missouri(state, side, name):
            return False if state.spaces[name].state == "Missouri" else self.loc(state, side, name)
        r = resolve_infantry_arrivals(s, self.graph, "CSA", without_missouri,
                                     choices={"borders": {"Missouri": "Jefferson City"}})
        self.assertEqual(s.spaces["Jefferson City"].infantry["CSA"], 1)
        self.assertTrue(any(p.get("loc_exception") == "10.44" for p in r.details["placements"]))

    def test_strategic_infantry_rail_and_source_support(self):
        s = self.state(step="B"); before = s.total_infantry("USA")
        r = resolve_strategic_movement(s, self.graph, "USA", (StrategicTransfer("Springfield, IL", "Cairo", 1),), self.loc)
        self.assertEqual(s.spaces["Cairo"].infantry["USA"], 2)
        self.assertEqual(s.total_infantry("USA"), before)
        self.assertEqual(r.details["used"], 1)

    def test_neutral_route_can_feed_army_but_not_ordinary_stack(self):
        s = self.state("USA", "B")
        # PublishedPC-chain Cincinnati-Falmouth-Lexington has genuinely
        # neutral Border spaces; ordinary rail can't receive into neutralKY.
        s.armies["Army of the Cumberland"] = {"side": "USA", "space": "Lexington, KY", "commander": None,
                                       "subordinates": [], "cavalry": [], "elite": 0}
        s.spaces["Lexington, KY"].army = "Army of the Cumberland"
        s.spaces["Lexington, KY"].infantry["USA"] = 1
        ordinary = strategic_route(s, self.graph, "USA", StrategicTransfer("Cincinnati", "Lexington, KY", 1), self.loc)
        army = strategic_route(s, self.graph, "USA", StrategicTransfer("Cincinnati", "Lexington, KY", 1, "army_loc"), self.loc)
        self.assertEqual(ordinary.status, "blocked")
        self.assertEqual(army.status, "allowed")

    def test_port_transfer_cannot_run_guns_and_is_atomic(self):
        s = self.state(step="B"); before = s.canonical_hash()
        class Guns(ExampleSea):
            def assess_route(self, *args, **kwargs):
                return {"status": "allowed", "path": ("Washington, DC", "Fort Monroe"), "running_guns": True}
        with self.assertRaises(ValueError):
            resolve_strategic_movement(s, self.graph, "USA", (StrategicTransfer("Washington, DC", "Fort Monroe", 2, "naval"),), self.loc, naval=Guns())
        self.assertEqual(before, s.canonical_hash())

    def test_source_general_cannot_be_stranded_by_strategic_transfer(self):
        s = self.state("CSA", "B"); before = s.canonical_hash()
        with self.assertRaises((ValueError, RulesBlocked)):
            resolve_strategic_movement(s, self.graph, "CSA", (StrategicTransfer("Nashville", "Richmond", 1),), self.loc)
        self.assertEqual(before, s.canonical_hash())

    def test_moved_infantry_cannot_be_rerouted_as_fresh_sp(self):
        s = self.state(step="B"); before = s.canonical_hash()
        with self.assertRaises(ValueError):
            resolve_strategic_movement(s, self.graph, "USA", (
                StrategicTransfer("Springfield, IL", "Cairo", 1), StrategicTransfer("Cairo", "Springfield, IL", 2)), self.loc)
        self.assertEqual(before, s.canonical_hash())

    def test_capacity_limit15_and7(self):
        for side, excess in (("USA", 16), ("CSA", 8)):
            s = self.state(side, "B"); before = s.canonical_hash()
            with self.assertRaises(ValueError):
                resolve_strategic_movement(s, self.graph, side, (StrategicTransfer("Washington, DC", "Cairo", excess),), self.loc)
            self.assertEqual(before, s.canonical_hash())

    def test_entire_general_schedule_preserves_real_identities_and_optional_off(self):
        s = self.state()
        scheduled = [n for t in GENERAL_SCHEDULE.values() for rows in t.values() for n in rows]
        self.assertEqual(len(scheduled), len(set(scheduled)))
        self.assertTrue(set(scheduled) <= set(s.generals))
        self.assertNotIn("Sheridan (infantry)", scheduled)
        self.assertNotIn("Kilpatrick", scheduled)
        self.assertEqual(GENERAL_SCHEDULE[3]["USA"], ())
        self.assertEqual(set(GENERAL_SCHEDULE[2]["CSA"]), {"Bragg", "Smith", "Stuart"})

    def test_actual_summer_cohort_and_blind_handling(self):
        s = self.state(step="C"); s.spaces["Washington, DC"].infantry["USA"] = 13
        before = s.total_infantry("USA")
        r = resolve_general_arrivals(s, "USA", self.loc)
        self.assertEqual(len(s.blind_arrivals), 7)
        self.assertTrue(all("general" not in t for t in r.details["public_placements"]))
        self.assertEqual(s.total_infantry("USA"), before)
        view = s.public_view("USA")
        self.assertTrue(all(n not in view["generals"] for n in GENERAL_SCHEDULE[2]["USA"]))

    def test_hidden_identity_permutation_does_not_change_destinations(self):
        snapshots = []
        for seed in (1, 19):
            s = self.state(step="C", seed=seed); s.spaces["Washington, DC"].infantry["USA"] = 13
            receipt = resolve_general_arrivals(s, "USA", self.loc)
            snapshots.append(receipt.details["public_placements"])
        self.assertEqual(snapshots[0], snapshots[1])

    def test_returning_regular_and_cavalry_due_are_in_real_cohort(self):
        s = self.state("USA", "C", turn=3)
        s.generals["McDowell"].update(status="returning", space=None, return_turn=3)
        s.spaces["Washington, DC"].generals.remove("McDowell")
        s.armies["Army of the Potomac"]["commander"] = None
        r = resolve_general_arrivals(s, "USA", self.loc)
        self.assertEqual(r.details["cohort_counts"], {"regular": 1, "cavalry": 0})
        self.assertTrue(r.details["public_placements"][0]["first_for_leaderless_army"])

    def test_cavalry_reveal_consumes_existing_infantry_and_simultaneous_phase(self):
        s = self.state("CSA", "C"); s.spaces["Richmond"].infantry["CSA"] = 4
        s.spaces["Nashville"].infantry["CSA"] = 2
        s.spaces["Manassas"].infantry["CSA"] = 6
        before = s.total_infantry("CSA")
        resolve_general_arrivals(s, "CSA", self.loc, placements=(("regular", "Richmond"), ("regular", "Nashville"), ("cavalry", "Manassas")))
        self.assertEqual(s.total_infantry("CSA"), before)
        with self.assertRaises(ValueError):
            resolve_general_reveal(s)
        s.phase = "general_reveal"
        resolve_general_reveal(s)
        self.assertEqual(s.total_infantry("CSA"), before - 1)
        self.assertIn("Stuart", s.cavalry)
        self.assertEqual(s.cavalry["Stuart"]["space"], "Manassas")

    def test_general_capacity_failure_rolls_back_randomness_and_pool(self):
        s = self.state("CSA", "C"); before = s.canonical_hash()
        with self.assertRaises(ValueError):
            resolve_general_arrivals(s, "CSA", self.loc, placements=(("regular", "Manassas"), ("regular", "Manassas"), ("cavalry", "Manassas")))
        self.assertEqual(before, s.canonical_hash())

    def test_real_phase_driver_reaches_deal_only_after_both_sides_and_reveal(self):
        s = self.state(); driver = TurnDriver(s)
        register_reinforcements(driver, self.graph, self.loc)
        phases = []
        while s.phase != "deal":
            phases.append(s.phase); driver.advance_phase()
        self.assertEqual(phases, ["reinforcement_A_USA", "reinforcement_A_CSA", "reinforcement_B_USA", "reinforcement_B_CSA",
                                  "reinforcement_C_USA", "reinforcement_C_CSA", "general_reveal"])
        self.assertEqual(len([n for n in s.generals if s.generals[n]["status"] == "face_down"]), 0)
        self.assertEqual(len(s.cavalry), 1)

    def test_due_killed_cavalry_sp_is_never_silently_skipped(self):
        s = self.state()
        s.cavalry_sp_return_track = [{"side": "USA", "return_turn": 2, "cause": "5.54 actual general death"}]
        before = s.canonical_hash()
        with self.assertRaises(RulesBlocked) as error:
            resolve_infantry_arrivals(s, self.graph, "USA", self.loc)
        self.assertEqual(error.exception.subsystem, "cavalry_sp_reinforcement")
        self.assertEqual(before, s.canonical_hash())
        s.phase = "general_reveal"; before = s.canonical_hash()
        with self.assertRaises(RulesBlocked):
            resolve_general_reveal(s)
        self.assertEqual(before, s.canonical_hash())

    def test_fort_marker_returns_at_end_of_actual_reinforcements(self):
        s = self.state(turn=3, step="C")
        s.spaces["Washington, DC"].fort = None
        s.fort_return_track = [{"side": "USA", "return_turn": 3, "cause": "actual prior destruction"}]
        s.validate()
        self.assertEqual(s.available_forts["USA"], 11)
        s.phase = "general_reveal"
        r = resolve_general_reveal(s)
        self.assertEqual(s.available_forts["USA"], 12)
        self.assertEqual(len(r.details["forts_returned"]), 1)
        self.assertEqual(s.fort_return_track, [])

    def test_eastern_pro_union_map_property_omissions_cannot_allow_arrivals(self):
        s = self.state("CSA")
        r = resolve_infantry_arrivals(s, self.graph, "CSA", self.loc)
        forbidden = {"Clinton", "Cleveland, TN", "Knoxville", "Rodgersville",
                     "Morgantown", "Greenville, SC", "Spartanburg", "Alston"}
        self.assertFalse(any(p["space"] in forbidden for p in r.details["placements"] if p["source"] == "original_state"))
        before = s.canonical_hash()
        with self.assertRaises(ValueError):
            resolve_infantry_arrivals(s, self.graph, "CSA", self.loc,
                                     choices={"states": ("Nashville", "Little Rock", "Mobile", "Atlanta", "Alston",
                                                         "Jackson, MS", "Baldwin", "Monroe", "Wilmington, NC")})
        self.assertEqual(before, s.canonical_hash())

    def test_actual_paid_st_marks_event_opens_reinforcement_port(self):
        from src.simulation.board_events import play_board_event, BoardEventContext
        from src.simulation.naval import NavalResolver
        s = self.state("CSA")
        self.assertFalse(blockade_port_open(s, self.graph, "St. Marks"))
        s.deck.draw_pile.remove(117); s.hands["CSA"].append(117)
        s.phase = "strategy"; s.current_side = "CSA"
        play_board_event(TurnDriver(s), "CSA", 117, {"placements": ["St. Marks", "St. Marks"]},
                         BoardEventContext(graph=self.graph))
        self.assertTrue(s.event_flags["st_marks_blockade_runner"])
        self.assertTrue(blockade_port_open(s, self.graph, "St. Marks", NavalResolver(s, self.graph)))

    def test_mississippi_control_is_not_confederate_pc_control(self):
        from src.simulation.naval import NavalResolver
        s = self.state("CSA")
        for _, space in s.spaces.items():
            if space.fort == "CSA":
                space.fort = None; s.available_forts["CSA"] += 1
            if space.coastal_fort:
                space.pc = "USA"
        s.validate()
        self.assertTrue(_mississippi(NavalResolver(s, self.graph), s))
        with self.assertRaises(RulesBlocked):
            _mississippi(None, s)


if __name__ == "__main__":
    unittest.main()
