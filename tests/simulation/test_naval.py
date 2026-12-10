"""Source-based naval examples; these methods are not played games."""
import unittest

from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.state import new_1861_state


class NavalExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = MapGraph.load()

    def setUp(self):
        self.state = new_1861_state(41)

    def resolver(self):
        return NavalResolver(self.state, self.graph)

    def clear_blockers(self):
        for s in self.state.spaces.values():
            s.fort = None
            s.naval_weapons.clear()
        for p in self.resolver().coastal_forts:
            self.state.spaces[p].pc = "USA"

    def edge(self, a, b, bar=None):
        rows = [e for e in self.graph.edges
                if {a, b} == {e["a"], e["b"]} and set(e["modes"]) & {"road", "rail"}]
        return next(e for e in rows if bar is None or e["blue_bar_at_endpoints"] == bar)

    def test_all64_actual_port_identities_covered(self):
        n = self.resolver()
        self.assertTrue(n.complete_port_inventory)
        self.assertEqual(64, len(n.port_stations))
        self.assertFalse(n.missing_ports)
        self.assertFalse(n.invalid_ports)

    def test_opening_denies_southern_river_regions(self):
        n = self.resolver()
        for p in ("Columbus, KY", "New Madrid", "Memphis", "Vicksburg", "New Orleans",
                  "Little Rock", "Arkansas Post", "Yazoo City", "Alexandria", "Shreveport",
                  "Dover, TN", "Nashville", "Pittsburg Landing", "Decatur, AL"):
            self.assertIs(n.naval_control(p), False, p)
        for p in ("Cairo", "Paducah", "Wheeling", "St. Louis", "Louisville"):
            self.assertIs(n.naval_control(p), True, p)

    def test_capture_columbus_opens_mississippi_but_not_cumberland(self):
        self.state.spaces["Columbus, KY"].fort = None
        self.state.spaces["Columbus, KY"].pc = "USA"
        n = self.resolver()
        for p in ("New Madrid", "Memphis", "New Orleans", "Yazoo City", "Little Rock", "Shreveport"):
            self.assertIs(n.naval_control(p), True, p)
        self.assertIs(n.naval_control("Nashville"), False)
        self.assertIs(n.naval_control("Forts St. Philip/Jackson"), False)

    def test_capture_southern_coastal_fort_opens_rivers_from_sea(self):
        self.state.spaces["Forts St. Philip/Jackson"].pc = "USA"
        n = self.resolver()
        self.assertIs(n.naval_control("Columbus, KY"), False)
        for p in ("New Madrid", "Memphis", "Yazoo City", "Little Rock", "Shreveport"):
            self.assertIs(n.naval_control(p), True, p)
        self.assertIs(n.naval_control("Nashville"), False)

    def test_printed_paducah_example_separates_dover_rivers(self):
        self.clear_blockers()
        self.state.spaces["Paducah"].fort = "CSA"
        n = self.resolver()
        for p in ("Pittsburg Landing", "Tuscumbia", "Decatur, AL"):
            self.assertIs(n.naval_control(p), False, p)
        for p in ("Dover, TN", "Clarksville, TN", "Nashville"):
            self.assertIs(n.naval_control(p), True, p)
        self.assertIs(n.river_control("Dover, TN", "T"), False)
        self.assertIs(n.river_control("Dover, TN", "C"), True)
        self.assertIs(n.crossed_bar_control("Dover, TN"), False)

    def test_printed_dover_fort_denies_both_rivers(self):
        self.clear_blockers()
        self.state.spaces["Dover, TN"].fort = "CSA"
        n = self.resolver()
        for p in ("Dover, TN", "Clarksville, TN", "Nashville", "Pittsburg Landing", "Tuscumbia", "Decatur, AL"):
            self.assertIs(n.naval_control(p), False, p)

    def test_printed_bracket_vicksburg_columbus_tributaries(self):
        self.clear_blockers()
        for p in ("Vicksburg", "Columbus, KY"):
            self.state.spaces[p].fort = "CSA"
        n = self.resolver()
        for p in ("Columbus, KY", "New Madrid", "Memphis", "Yazoo City", "Arkansas Post", "Little Rock"):
            self.assertIs(n.naval_control(p), False, p)
        for p in ("Grand Gulf", "Port Hudson", "Alexandria", "Shreveport"):
            self.assertIs(n.naval_control(p), True, p)

    def test_bracket_moved_to_port_hudson_denies_red_river(self):
        self.clear_blockers()
        for p in ("Port Hudson", "Columbus, KY"):
            self.state.spaces[p].fort = "CSA"
        n = self.resolver()
        for p in ("Vicksburg", "Grand Gulf", "Alexandria", "Grand Ecore", "Shreveport"):
            self.assertIs(n.naval_control(p), False, p)

    def test_printed_ohio_wabash_mississippi_bracket_denies_cairo(self):
        self.clear_blockers()
        for p in ("St. Louis", "Vincennes", "Louisville"):
            self.state.spaces[p].fort = "CSA"
        self.state.spaces["Forts St. Philip/Jackson"].pc = "CSA"
        n = self.resolver()
        for p in ("Cairo", "Paducah", "Evansville"):
            self.assertIs(n.naval_control(p), False, p)

    def test_single_upstream_fort_does_not_cut_both_main_river_sources(self):
        self.clear_blockers()
        self.state.spaces["Vicksburg"].fort = "CSA"
        n = self.resolver()
        self.assertIs(n.naval_control("Vicksburg"), False)
        self.assertIs(n.naval_control("Memphis"), True)
        self.assertIs(n.naval_control("Grand Gulf"), True)

    def test_sp_pc_torpedo_hunley_do_not_block_pressure(self):
        self.clear_blockers()
        s = self.state.spaces["Vicksburg"]
        s.pc = "CSA"
        s.infantry["CSA"] = 5
        s.naval_weapons = {"torpedoes": "CSA", "Hunley": "CSA"}
        self.assertIs(self.resolver().naval_control("Vicksburg"), True)
        s.naval_weapons["ironclad"] = "CSA"
        self.assertIs(self.resolver().naval_control("Vicksburg"), False)

    def test_unknown_weapon_propagates_only_when_material(self):
        self.clear_blockers()
        self.state.spaces["Vicksburg"].naval_weapons = {"unrecognized defense": "CSA"}
        n = self.resolver()
        self.assertIsNone(n.naval_control("Vicksburg"))
        self.assertIs(n.naval_control("Memphis"), True)

    def test_potomac_fort_and_ironclad_deny_washington(self):
        self.clear_blockers()
        self.state.spaces["Acquia Creek"].fort = "CSA"
        n = self.resolver()
        self.assertIs(n.naval_control("Washington, DC"), False)
        self.state.spaces["Acquia Creek"].fort = None
        self.state.spaces["Acquia Creek"].naval_weapons = {"ironclad": "CSA"}
        self.assertIs(self.resolver().naval_control("Washington, DC"), False)

    def test_coastal_guard_requires_pc_not_occupying_union_sp(self):
        self.state.spaces["Fort Sumter"].infantry["USA"] = 1
        n = self.resolver()
        self.assertIs(n.naval_control("Charleston, SC"), False)
        self.state.spaces["Fort Sumter"].pc = "USA"
        self.assertIs(self.resolver().naval_control("Charleston, SC"), True)

    def test_682_coastal_guard_blocks_upriver_landing_but_not_transit(self):
        n = self.resolver()
        landing = n.assess_route("USA", "St. Louis", "New Orleans", allow_run_guns=True)
        self.assertEqual("blocked", landing.status)
        self.assertIn("6.82", landing.reason)
        assault = n.assess_route("USA", "St. Louis", "Forts St. Philip/Jackson", allow_run_guns=True)
        self.assertEqual("allowed", assault.status)
        self.assertIn("New Orleans", assault.path[:-1])
        self.assertEqual(("Columbus, KY",), assault.running_guns)

    def test_682_union_occupation_of_guard_is_insufficient_until_pc(self):
        guard = self.state.spaces["Forts St. Philip/Jackson"]
        self.state.spaces["St. Louis"].infantry["USA"] -= 1
        guard.infantry["USA"] += 1
        self.assertEqual("CSA", guard.control)
        landing = self.resolver().assess_route("USA", "St. Louis", "New Orleans", allow_run_guns=True)
        self.assertEqual("blocked", landing.status)
        guard.pc = "USA"
        landing = self.resolver().assess_route("USA", "St. Louis", "New Orleans", allow_run_guns=True)
        self.assertEqual("allowed", landing.status)

    def test_682_destination_guard_applies_to_strategic_retreat_not_river_loc(self):
        self.state.spaces["Columbus, KY"].fort = None
        self.state.spaces["New Orleans"].pc = "USA"
        for purpose in ("strategic", "retreat"):
            denied = self.resolver().assess_route("USA", "St. Louis", "New Orleans", purpose=purpose)
            self.assertEqual("blocked", denied.status, purpose)
            self.assertIn("6.82", denied.reason)
        loc = self.resolver().assess_route("USA", "St. Louis", "New Orleans", purpose="loc")
        self.assertEqual("allowed", loc.status)
        self.state.spaces["Forts St. Philip/Jackson"].pc = "USA"
        for purpose in ("strategic", "retreat"):
            admitted = self.resolver().assess_route("USA", "St. Louis", "New Orleans", purpose=purpose)
            self.assertEqual("allowed", admitted.status, purpose)

    def test_682_all_eight_associated_ports_require_actual_guard_control(self):
        guards = dict(self.resolver().guards)
        self.assertEqual(8, len(guards))
        for port, fort in guards.items():
            self.state.spaces[fort].pc = "CSA"
            denied = self.resolver().assess_route("USA", "Annapolis", port, allow_run_guns=True)
            self.assertEqual("blocked", denied.status, port)
            self.assertIn("6.82", denied.reason, port)
            self.state.spaces[fort].pc = "USA"
            admitted = self.resolver().assess_route("USA", "Annapolis", port, allow_run_guns=True)
            self.assertEqual("allowed", admitted.status, port)

    def test_current_mississippi_ignores_old_award_flag(self):
        self.clear_blockers()
        self.state.mississippi_bonus_awarded = True
        self.assertIs(self.resolver().mississippi_control(), True)
        self.state.spaces["Dover, TN"].fort = "CSA"
        self.assertIs(self.resolver().mississippi_control(), False)

    def test_union_can_enter_paducah_only_by_correct_parallel_edge(self):
        self.state.spaces["Paducah"].fort = "CSA"
        n = self.resolver()
        north = self.edge("Cairo", "Paducah", {"Cairo": False, "Paducah": True})
        south = self.edge("Cairo", "Paducah", {"Cairo": True, "Paducah": False})
        self.assertIs(n.crossing_allowed("USA", "Cairo", "Paducah", north), False)
        self.assertIs(n.crossing_allowed("USA", "Cairo", "Paducah", south), True)

    def test_csa_dover_crossing_uses_tennessee_not_port_control(self):
        self.clear_blockers()
        self.state.spaces["Paducah"].fort = "CSA"
        n = self.resolver()
        edge = self.edge("McKenzie", "Dover, TN")
        self.assertIs(n.naval_control("Dover, TN"), True)
        self.assertIs(n.crossing_allowed("CSA", "McKenzie", "Dover, TN", edge), True)
        self.assertIs(n.crossing_allowed("CSA", "Dover, TN", "McKenzie", edge), True)
        edge = self.edge("Dover, TN", "Clarksville, TN")
        self.assertIs(n.crossing_allowed("CSA", "Dover, TN", "Clarksville, TN", edge), False)

    def test_a_planned_route_reports_its_forbidden_confederate_crossing(self):
        # Rules services check a planned move's crossings before execution
        # (an event's concentration move as much as a normal move).
        from src.simulation.military import MilitaryStep
        from src.simulation.services import RulesServices
        self.clear_blockers()
        self.state.spaces["Paducah"].fort = "CSA"
        services = RulesServices(self.state, self.graph)
        edge = self.edge("Dover, TN", "Clarksville, TN")
        step = MilitaryStep("move", destination="Clarksville, TN", edge_id=edge["source_record_id"], mode=edge["modes"][0])
        self.assertIs(services.route_crossings(self.state, "CSA", "Dover, TN", (step,), {}), False)
        edge = self.edge("McKenzie", "Dover, TN")
        step = MilitaryStep("move", destination="Dover, TN", edge_id=edge["source_record_id"], mode=edge["modes"][0])
        self.assertIs(services.route_crossings(self.state, "CSA", "McKenzie", (step,), {}), True)

    def test_crossing_enemy_fort_exit_differs_from_entry(self):
        self.clear_blockers()
        self.state.spaces["Washington, DC"].fort = "USA"
        self.state.spaces["Acquia Creek"].fort = "CSA"
        edge = self.edge("Manassas", "Washington, DC")
        n = self.resolver()
        self.assertIs(n.crossing_allowed("CSA", "Manassas", "Washington, DC", edge), False)
        self.assertIs(n.crossing_allowed("CSA", "Washington, DC", "Manassas", edge), True)

    def test_union_naval_route_passes_sp_pc_and_one_fort_with_guns(self):
        n = self.resolver()
        self.state.spaces["Clarksville, TN"].infantry["CSA"] = 3
        result = n.assess_route("USA", "Cairo", "Nashville", allow_run_guns=True)
        self.assertEqual("allowed", result.status)
        self.assertEqual(("Dover, TN",), result.running_guns)
        self.assertEqual(("Cairo", "Paducah", "Dover, TN", "Clarksville, TN", "Nashville"), result.path)
        self.assertEqual("blocked", n.assess_route("USA", "Cairo", "Nashville").status)

    def test_naval_route_cannot_run_two_forts(self):
        self.state.spaces["Paducah"].fort = "CSA"
        result = self.resolver().assess_route("USA", "Cairo", "Nashville", allow_run_guns=True)
        self.assertEqual("blocked", result.status)

    def test_ironclad_can_be_entered_but_not_passed(self):
        self.state.spaces["Dover, TN"].fort = None
        self.state.spaces["Dover, TN"].naval_weapons = {"ironclad": "CSA"}
        n = self.resolver()
        self.assertEqual("allowed", n.assess_route("USA", "Cairo", "Dover, TN").status)
        self.assertEqual("blocked", n.assess_route("USA", "Cairo", "Nashville", allow_run_guns=True).status)

    def test_coastal_fort_can_be_attacked_cannot_be_passed(self):
        n = self.resolver()
        self.assertEqual("allowed", n.assess_route("USA", "Fort Monroe", "Fort Sumter").status)
        self.assertEqual("blocked", n.assess_route("USA", "Fort Monroe", "Charleston, SC", allow_run_guns=True).status)
        self.state.spaces["Fort Sumter"].pc = "USA"
        self.assertEqual("allowed", self.resolver().assess_route("USA", "Fort Monroe", "Charleston, SC").status)

    def test_10_23_strategic_never_runs_guns(self):
        self.state.spaces["Nashville"].pc = "USA"
        n = self.resolver()
        self.assertEqual("blocked", n.assess_route("USA", "Cairo", "Nashville", purpose="strategic", allow_run_guns=True).status)
        self.state.spaces["Dover, TN"].fort = None
        self.assertEqual("allowed", self.resolver().assess_route("USA", "Cairo", "Nashville", purpose="strategic").status)

    def test_csa_river_and_associated_coastal_only_no_ocean(self):
        n = self.resolver()
        self.assertEqual("allowed", n.assess_route("CSA", "Dover, TN", "Nashville").status)
        self.assertEqual("allowed", n.assess_route("CSA", "Fort Sumter", "Charleston, SC").status)
        self.assertEqual("blocked", n.assess_route("CSA", "Charleston, SC", "Savannah").status)
        self.assertEqual("blocked", n.assess_route("CSA", "Dover, TN", "Cairo").status)

    def test_csa_cannot_enter_union_sp_even_with_control_denied(self):
        self.state.spaces["Clarksville, TN"].infantry["USA"] = 1
        self.assertEqual("blocked", self.resolver().assess_route("CSA", "Dover, TN", "Nashville").status)

    def test_union_loc_never_passes_fort_even_when_guns_possible(self):
        n = self.resolver()
        self.assertEqual("blocked", n.assess_route("USA", "Cairo", "Nashville", purpose="loc", allow_run_guns=True).status)
        self.assertEqual("allowed", n.assess_route("USA", "Cairo", "Nashville", allow_run_guns=True).status)

    def test_river_loc_accounts_for_actual_intermediate_control(self):
        self.clear_blockers()
        self.state.spaces["Vicksburg"].fort = "CSA"
        self.state.spaces["Columbus, KY"].fort = "CSA"
        n = self.resolver()
        self.assertEqual("blocked", n.assess_route("USA", "New Madrid", "Yazoo City", purpose="loc").status)
        self.state.spaces["Memphis"].pc = "USA"
        self.state.spaces["Memphis"].infantry["CSA"] = 0
        self.state.spaces["Yazoo City"].pc = "USA"
        self.assertEqual("allowed", self.resolver().assess_route("USA", "New Madrid", "Yazoo City", purpose="loc").status)

    def test_explicit_path_cannot_skip_actual_intermediate_port(self):
        n = self.resolver()
        self.assertEqual("blocked", n.assess_route("USA", "Cairo", "Nashville", path=("Cairo", "Nashville"), allow_run_guns=True).status)
        self.assertEqual("allowed", n.assess_route("USA", "Cairo", "Nashville", path=("Cairo", "Paducah", "Dover, TN", "Clarksville, TN", "Nashville"), allow_run_guns=True).status)

    def test_blockade_port_requires_other_resource_and_fort_control(self):
        n = self.resolver()
        self.assertIs(n.blockade_port_open("Charleston, SC", lambda *args: True), True)
        self.assertIs(n.blockade_port_open("Charleston, SC", lambda *args: False), False)
        self.state.spaces["Fort Sumter"].pc = "USA"
        self.assertIs(self.resolver().blockade_port_open("Charleston, SC", lambda *args: True), False)

    def test_st_marks_needs_actual_event_flag(self):
        n = self.resolver()
        self.assertIs(n.blockade_port_open("St. Marks", lambda *args: True), False)
        self.state.event_flags["st_marks_blockade_runner"] = True
        self.assertIs(self.resolver().blockade_port_open("St. Marks", lambda *args: True), True)
        self.state.event_flags["st_marks_blockade_runner"] = False
        self.assertIs(self.resolver().blockade_port_open("St. Marks", lambda *args: True), False)

    def test_csa_cannot_begin_riverine_in_union_naval_control(self):
        self.assertEqual("blocked", self.resolver().assess_route("CSA", "Paducah", "Dover, TN").status)

    def test_dover_is_not_an_inland_water_shortcut_between_rivers(self):
        self.clear_blockers()
        self.state.spaces["Nashville"].pc = "USA"
        result = self.resolver().assess_route("USA", "Nashville", "Pittsburg Landing")
        self.assertEqual("allowed", result.status)
        self.assertIn("Paducah", result.path)
        self.assertEqual(result.path.count("Dover, TN"), 2)

    def test_two_physical_dover_fort_passes_are_not_one_assumed_guns_roll(self):
        self.clear_blockers()
        self.state.spaces["Nashville"].pc = "USA"
        self.state.spaces["Dover, TN"].fort = "CSA"
        result = self.resolver().assess_route("USA", "Nashville", "Pittsburg Landing", allow_run_guns=True)
        self.assertEqual("unknown", result.status)

    def test_official_qa_pittsburgh_nonnavigable_head_fort_blocks_pressure(self):
        self.clear_blockers()
        for name in ('Pittsburgh','Louisville'):
            self.state.spaces[name].fort='CSA'
        n=self.resolver()
        self.assertIs(n.naval_control('Wheeling'),False)
        self.assertIs(n.naval_control('Parkersburg'),False)
        self.assertIsNone(n.naval_control('Pittsburgh'))
        self.assertNotIn('Pittsburgh',n.port_stations)

    def test_lafayette_head_and_vincennes_bracket_wabash_pressure(self):
        self.clear_blockers()
        for name in ('La Fayette','Vincennes'):
            self.state.spaces[name].fort='CSA'
        self.assertIs(self.resolver().naval_control('Terre Haute'),False)
        self.assertNotIn('La Fayette',self.resolver().port_stations)


if __name__ == "__main__":
    unittest.main()
