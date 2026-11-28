"""Independent source-derived administration/supply/attrition contracts.

These constructed positions are component checks, never complete games.
Positive location proofs use the actual source graph and SupplyResolver. The
two OOS attrition contracts explicitly declare that limited fixture fact; the
script does not pretend the positive-only resolver proves complete negatives.
"""
from __future__ import annotations
from pathlib import Path
import hashlib
import io
import json
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.simulation.state import new_1861_state, RulesBlocked, WorldState
from src.simulation.graph import MapGraph
from src.simulation.runner import attach_known_map_properties
from src.simulation.supply import SupplyResolver
from src.simulation.turns import TurnDriver
from src.simulation.administration import (play_relieve_commander, force_capital_flight,
    resolve_capital_relocation, legal_capital_sites)
from src.simulation.phase_actions import resolve_attrition_with_choices
from src.simulation.battle import apply_force_loss


def put_general(state, name, space):
    previous = state.generals[name].get("space")
    if previous is not None:
        state.spaces[previous].generals.remove(name)
    state.generals[name].update(status="map", revealed=True, space=space)
    state.spaces[space].generals.append(name)


def held(state, side, card):
    for zone in [state.deck.draw_pile, state.deck.discard, state.deck.removed, *state.hands.values()]:
        if card in zone:
            zone.remove(card)
    state.hands[side].append(card)
    state.phase = "strategy"; state.current_side = side


class SourceContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = MapGraph.load()

    def state(self):
        s = new_1861_state(19061)
        attach_known_map_properties(s, self.graph)
        return s

    def loc(self, state, side, name):
        return SupplyResolver(state, self.graph).loc(side, name)

    def relief(self):
        s = self.state(); put_general(s, "McClellan", "Washington, DC")
        s.armies["Army of the Potomac"]["subordinates"] = ["McClellan"]
        s.validate(); return s

    def test_previous_turn_own_loss_survives_actual_deal_reset(self):
        s = self.relief(); s.turn = 2
        s.logs.extend([
            {"kind": "battle", "turn": 1, "size": "large", "winner": "CSA", "attacker_side": "USA",
             "armies": {"USA": "Army of the Potomac"}, "owning_normal_round": {"USA": 4}},
            {"kind": "normal", "turn": 1, "side": "USA", "normal_round": 4},
        ])
        s.normal_round["USA"] = 4
        driver = TurnDriver(s); driver.deal(); driver.choose_first("USA")
        self.assertEqual(s.normal_round["USA"], 0)
        card = next(n for n in s.hands["USA"] if n not in {14, 81, 82})
        receipt = play_relieve_commander(driver, "USA", card, "Army of the Potomac", "McClellan")
        self.assertTrue(receipt.details["large_defeat_discount"])
        self.assertEqual(s.sw["USA"], {"value": 97, "direction": "-"})

    def test_later_enemy_round_defeat_preserves_own_last_round_discount(self):
        s = self.relief(); held(s, "USA", 58); s.normal_round["USA"] = 3
        for attacker in ("USA", "CSA"):
            s.logs.append({"kind": "battle", "turn": 1, "size": "large", "winner": "CSA", "attacker_side": attacker,
                           "armies": {"USA": "Army of the Potomac"}, "owning_normal_round": {"USA": 3}})
        receipt = play_relieve_commander(TurnDriver(s), "USA", 58, "Army of the Potomac", "McClellan")
        self.assertTrue(receipt.details["large_defeat_discount"])

    def test_missing_actual_old_round_record_blocks_material_discount(self):
        s = self.relief(); held(s, "USA", 58); s.turn = 2
        s.logs.append({"kind": "battle", "turn": 1, "size": "large", "winner": "CSA", "attacker_side": "USA",
                       "armies": {"USA": "Army of the Potomac"}, "owning_normal_round": {"USA": 4}})
        before = s.canonical_hash()
        with self.assertRaises(RulesBlocked):
            play_relieve_commander(TurnDriver(s), "USA", 58, "Army of the Potomac", "McClellan")
        self.assertEqual(before, s.canonical_hash())

    def test_actual_medium_defeat_does_not_discount_published_six(self):
        s = self.relief(); held(s, "USA", 58); s.normal_round["USA"] = 3
        s.sw["USA"] = {"value": 96, "direction": "-"}
        s.logs.append({"kind": "battle", "turn": 1, "size": "medium", "winner": "CSA", "attacker_side": "USA",
                       "armies": {"USA": "Army of the Potomac"}, "owning_normal_round": {"USA": 3}})
        play_relieve_commander(TurnDriver(s), "USA", 58, "Army of the Potomac", "McClellan")
        self.assertEqual(s.sw["USA"], {"value": 90, "direction": "-"})

    def test_promoted_second_does_not_leave_stale_designation_for_next_loss(self):
        s = self.relief(); held(s, "USA", 58)
        s.spaces["Washington, DC"].infantry["USA"] = 3
        for name in ("Grant", "Burnside", "Buell", "Meade"):
            put_general(s, name, "Washington, DC")
        army = s.armies["Army of the Potomac"]
        army.update(subordinates=["McClellan", "Grant", "Burnside", "Buell", "Meade"], second_in_command="McClellan")
        s.validate()
        play_relieve_commander(TurnDriver(s), "USA", 58, "Army of the Potomac", "McClellan")
        def enemy_choice(view, side, eligible, count):
            self.assertNotIn("Grant", eligible)
            self.assertNotIn("McClellan", eligible)
            self.assertEqual(count, 1)
            return ("Buell",)
        apply_force_loss(s, "USA", "Washington, DC", 2, cause="constructed subsequent actual SP loss",
                         context={"choose_excess_generals": enemy_choice})
        self.assertEqual(s.generals["Buell"]["status"], "returning")
        self.assertEqual(s.armies["Army of the Potomac"]["commander"], "McClellan")
        self.assertEqual(s.generals["Grant"]["space"], "Washington, DC")

    def test_capital_flight_and_real_loc_designated_replacement(self):
        s = self.state(); s.phase = "strategy"; s.current_side = "USA"
        s.spaces["Richmond"].infantry = {"USA": 2, "CSA": 0}
        force_capital_flight(s, "CSA", captured_space="Richmond")
        self.assertEqual(s.sw["CSA"], {"value": 82, "direction": "-"})
        s.phase = "capital_relocation"; s.current_side = None
        legal, _, _ = legal_capital_sites(s, "CSA", self.loc)
        self.assertIn("Atlanta", legal)
        self.assertEqual(self.loc(s, "CSA", "Atlanta").status, "supplied")
        resolve_capital_relocation(s, self.loc, {"CSA": "Atlanta"})
        self.assertEqual(s.capitals["CSA"], "Atlanta")
        self.assertEqual(s.sw["CSA"], {"value": 82, "direction": "-"})

    def test_real_loc_nondesignated_csa_replacement_pays_exact_additional_ten(self):
        s = self.state(); s.phase = "strategy"; s.current_side = "USA"
        s.spaces["Richmond"].infantry = {"USA": 2, "CSA": 0}
        force_capital_flight(s, "CSA", captured_space="Richmond")
        s.phase = "capital_relocation"; s.current_side = None
        self.assertEqual(self.loc(s, "CSA", "Weldon").status, "supplied")
        resolve_capital_relocation(s, self.loc, {"CSA": "Weldon"})
        self.assertEqual(s.sw["CSA"], {"value": 72, "direction": "-"})

    def test_supplied_border_site_is_not_original_union_home_capital_site(self):
        s = self.state(); s.phase = "capital_relocation"; s.capitals["USA"] = None
        s.spaces["Louisville"].pc = "USA"
        self.assertEqual(self.loc(s, "USA", "Louisville").status, "supplied")
        before = s.canonical_hash()
        with self.assertRaises(ValueError):
            resolve_capital_relocation(s, self.loc, {"USA": "Louisville"})
        self.assertEqual(before, s.canonical_hash())

    def test_no_voluntary_present_capital_relocation_with_actual_loc(self):
        s = self.state(); s.phase = "capital_relocation"; before = s.canonical_hash()
        self.assertEqual(self.loc(s, "USA", "Philadelphia").status, "supplied")
        with self.assertRaises(ValueError):
            resolve_capital_relocation(s, self.loc, {"USA": "Philadelphia"})
        self.assertEqual(before, s.canonical_hash())

    def test_one_force_valley_benefit_uses_actual_destination_loc(self):
        s = self.state(); s.phase = "attrition"
        s.spaces["Manassas"].infantry["CSA"] = 4
        s.spaces["Winchester, VA"].infantry["CSA"] = 4
        # This is an explicit bounded OOS fixture, NOT a negative conclusion
        # from the positive-only resolver. The Valley route itself is proved.
        def ordinary(work, side, name):
            if side == "CSA" and name in {"Manassas", "Winchester, VA"}:
                return False
            return self.loc(work, side, name)
        def valley(work, side, name):
            return SupplyResolver(work, self.graph).loc_to(side, name, ("Winchester, VA", "Staunton", "Strasburg"))
        proof = valley(s, "CSA", "Manassas")
        self.assertEqual(proof.status, "supplied")
        self.assertFalse(proof.evidence["ordinary_ultimate_supply_certified"])
        receipt = resolve_attrition_with_choices(s, ordinary, valley_space="Manassas", valley_loc=valley)
        rows = {x["space"]: x for x in receipt.details["losses"] if x["side"] == "CSA"}
        self.assertEqual((rows["Manassas"]["normal_loss"], rows["Manassas"]["forage_loss"], rows["Manassas"]["final_sp"]), (1, 0, 3))
        self.assertEqual((rows["Winchester, VA"]["normal_loss"], rows["Winchester, VA"]["forage_loss"], rows["Winchester, VA"]["final_sp"]), (1, 1, 2))

    def test_new_size_forage_matches_seven_five_four_source_example(self):
        s = self.state(); s.phase = "attrition"; s.event_flags["shenandoah_devastated"] = True
        s.spaces["Manassas"].infantry["CSA"] = 7
        def ordinary(work, side, name):
            return False if (side, name) == ("CSA", "Manassas") else self.loc(work, side, name)
        receipt = resolve_attrition_with_choices(s, ordinary)
        row = next(x for x in receipt.details["losses"] if x["space"] == "Manassas")
        self.assertEqual((row["initial_sp"], row["normal_loss"], row["after_normal"], row["forage_loss"], row["final_sp"]), (7, 2, 5, 1, 4))

    def test_excluded_battle_approach_is_excluded_from_source_pair_too(self):
        s = self.state(); resolver = SupplyResolver(s, self.graph)
        proof = resolver.loc("CSA", "Manassas", excluded_space="Richmond")
        self.assertEqual(proof.status, "supplied")
        self.assertNotIn("Richmond", proof.path)
        evidence = proof.evidence["source_evidence"]
        for key in ("paired_source_path", "required_resource_path"):
            self.assertNotIn("Richmond", evidence.get(key, []))
        for link in evidence.get("links", []):
            self.assertNotEqual(link["from"], "Richmond"); self.assertNotEqual(link["to"], "Richmond")

    def test_whole_dover_port_fact_cannot_prove_western_bar(self):
        s = self.state()
        edge = next(e for e in self.graph.edges if {e["a"], e["b"]} == {"McKenzie", "Dover, TN"} and "rail" in e["modes"])
        self.assertIsNone(SupplyResolver(s, self.graph, lambda _: False)._land_allowed("CSA", "McKenzie", "Dover, TN", edge)[0])
        class Bar:
            def naval_control(self, name): return False
            def crossed_bar_control(self, name, supplied_edge):
                if supplied_edge["source_record_id"] != edge["source_record_id"]:
                    raise AssertionError("Exact physical bar context was not supplied")
                return True
        self.assertFalse(SupplyResolver(s, self.graph, Bar())._land_allowed("CSA", "McKenzie", "Dover, TN", edge)[0])

    def test_policy_view_hides_opposing_ep_qualification_and_future_randomness(self):
        s = self.state(); held(s, "USA", 58); held(s, "CSA", 81)
        s.ep_qualified_while_held = True
        first = s.public_view("USA")
        other = s.clone(); other.ep_qualified_while_held = False
        other.dice_rng_state = random.Random(934).getstate(); other.general_rng_state = random.Random(201).getstate()
        self.assertEqual(first, other.public_view("USA"))
        self.assertFalse(first["own_special_eligibility"]["81"])
        self.assertTrue(s.public_view("CSA")["own_special_eligibility"]["81"])
        self.assertNotIn("dice_rng_state", first)
        self.assertNotIn("general_rng_state", first)


def hashes():
    names = ["src/simulation/administration.py", "src/simulation/phase_actions.py", "src/simulation/supply.py",
             "src/simulation/state.py", "src/simulation/battle.py", "src/simulation/phases.py"]
    return {n: hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in names}


def run():
    before = hashes(); stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SourceContracts))
    after = hashes()
    receipt = {"scope": "Independent bounded source contracts; no games, strength, physical/browser or full-negative supply claim",
               "methods": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
               "source_stable": before == after, "source_hashes": after,
               "passed": result.wasSuccessful() and before == after,
               "rules_source_sha256": "4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4",
               "limits": ["Constructed named positions, not generated bot games",
                          "Two attrition cases explicitly stipulate ordinaryOOS; actual positive Valley/source paths are independently queried",
                          "Rendered2024pp20/21/35/38 read; source sections5.29/5.61/8.1-8.42/9/11.22-11.23/12.6",
                          "Same implementation/runtime, independent expected behavior and test author"],
               "test_output": stream.getvalue()}
    out = ROOT/"evidence/pass13/root_review_results.json"
    out.write_text(json.dumps(receipt, indent=2)+"\n")
    print(stream.getvalue())
    print(json.dumps({k: v for k, v in receipt.items() if k not in {"test_output", "limits", "source_hashes"}}, indent=2))
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(run())
