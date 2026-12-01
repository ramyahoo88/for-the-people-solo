"""Source-numbered event-effect assertions; no full-game result claim."""
from copy import deepcopy
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.simulation.events import (
    EventError, UnsupportedEvent, EffectPlan, apply_prepared_event,
    prepare_event, resolve_event_roll, ordinary_oc_event_effects, event_coverage,
)


def board(side="USA"):
    return {"phase": "strategy", "current_side": side,
            "sw": {"USA": {"value": 100, "direction": "-"},
                   "CSA": {"value": 100, "direction": "+"}},
            "blockade": 0, "amphibious": 0, "foreign_intervention": False,
            "opponent_card_count": 4, "spaces": {}}


class EventTests(unittest.TestCase):
    def run_event(self, n, side, state=None, choices=None):
        state = board(side) if state is None else state
        plan = prepare_event(n, side, state, (n,), choices)
        return plan, apply_prepared_event(state, plan)

    def test_brazil_matches_official_fall1861_example_fortune(self):
        # Printed p9: Brazil base+3, preceding Confederate93(-) ->98(+).
        state = board("CSA");state["sw"]["CSA"] = {"value": 93, "direction": "-"}
        plan, final = self.run_event(48, "CSA", state)
        self.assertEqual(final["sw"]["CSA"], {"value": 98, "direction": "+"})
        self.assertEqual(plan.disposition, "removed")
        self.assertEqual(state["sw"]["CSA"], {"value": 93, "direction": "-"})

    def test_cabinet_intrigue_actual_three_loss_and_fortune(self):
        state = board("CSA");state["sw"]["USA"] = {"value": 100, "direction": "+"}
        plan, final = self.run_event(12, "CSA", state)
        self.assertEqual(final["sw"]["USA"], {"value": 94, "direction": "-"})
        self.assertEqual(plan.disposition, "discard")

    def test_stop_the_war_does_not_clamp_or_declare_early_victory(self):
        state = board("CSA");state["sw"]["USA"] = {"value": 4, "direction": "+"}
        _, final = self.run_event(77, "CSA", state)
        self.assertEqual(final["sw"]["USA"], {"value": -4, "direction": "-"})
        self.assertNotIn("winner", final)

    def test_editorial_real_side_dependent_branches(self):
        _, union = self.run_event(120, "USA")
        self.assertEqual(union["sw"]["USA"], {"value": 103, "direction": "+"})
        state = board("CSA");state["sw"]["USA"]["direction"] = "+"
        _, confederate = self.run_event(120, "CSA", state)
        self.assertEqual(confederate["sw"]["USA"], {"value": 96, "direction": "-"})

    def test_food_shortage_real_blockade_scale_and_zero_preserves_direction(self):
        _, zero = self.run_event(45, "USA")
        self.assertEqual(zero["sw"]["CSA"], {"value": 100, "direction": "+"})
        state = board();state["blockade"] = 3
        _, loss = self.run_event(45, "USA", state)
        self.assertEqual(loss["sw"]["CSA"], {"value": 94, "direction": "-"})

    def test_track_caps_follow_foreign_intervention_and_floor(self):
        state = board();state["blockade"] = 4
        plan, normal = self.run_event(68, "USA", state)
        self.assertEqual(normal["blockade"], 5)
        self.assertEqual(plan.disposition, "removed")
        state["foreign_intervention"] = True
        _, capped = self.run_event(68, "USA", state)
        self.assertEqual(capped["blockade"], 4)
        csa = board("CSA")
        _, floor = self.run_event(128, "CSA", csa)
        self.assertEqual(floor["blockade"], 0)

    def test_program_faces_have_two_exclusive_choices(self):
        for n in (69, 71):
            with self.subTest(card=n):
                state = board()
                _, blockade = self.run_event(n, "USA", state, {"branch": "blockade"})
                _, amphibious = self.run_event(n, "USA", state, {"branch": "amphibious"})
                self.assertEqual((blockade["blockade"], blockade["amphibious"]), (1, 0))
                self.assertEqual((amphibious["blockade"], amphibious["amphibious"]), (0, 2))
                with self.assertRaises(EventError):prepare_event(n, "USA", state, (n,))
                with self.assertRaises(EventError):prepare_event(n, "USA", state, (n,), {"branch": "both"})

    def test_track_rating_not_confused_with_net_battle_drm_cap(self):
        #6.41 caps net amphibious battle category after subtraction, not stored value.
        state = board();state["amphibious"] = 4
        _, after = self.run_event(67, "USA", state)
        self.assertEqual(after["amphibious"], 6)
        self.assertEqual(after["blockade"], 0)

    def test_partial_alternatives_stop_instead_of_omitting_an_effect(self):
        with self.assertRaises(UnsupportedEvent):prepare_event(2, "CSA", board("CSA"), (2,), {"branch": "pc"})
        plan, final = self.run_event(2, "CSA", board("CSA"), {"branch": "sw"})
        self.assertEqual(final["sw"]["USA"]["value"], 98)
        for n in (26, 123):
            with self.subTest(card=n):
                with self.assertRaises(UnsupportedEvent):prepare_event(n, "CSA", board("CSA"), (n,))
                self.assertEqual(self.run_event(n, "USA")[0].disposition, "removed")

    def test_unsupported_mandatory_campaign_and_placement_do_not_become_noop(self):
        for n, side in [(81, "USA"), (82, "CSA"), (83, "USA"), (9, "USA"), (61, "USA"), (130, "USA")]:
            with self.subTest(card=n):
                with self.assertRaises(UnsupportedEvent):prepare_event(n, side, board(side), (n,))

    def test_enemy_oc_has_no_event_but_enemy_ec_cannot_fire(self):
        self.assertEqual(ordinary_oc_event_effects(12, "USA", (12,)), ())
        self.assertEqual(ordinary_oc_event_effects(14, "CSA", (14,)), ())
        with self.assertRaises(EventError):prepare_event(12, "USA", board(), (12,))
        for n in (14, 81, 82):
            with self.assertRaises(UnsupportedEvent):ordinary_oc_event_effects(n, "USA", (n,))

    def test_real_hand_and_actual_round_gates(self):
        for hand in [(), (12,), (68, 68), (68, 999), (68, True)]:
            with self.subTest(hand=hand):
                with self.assertRaises(EventError):prepare_event(68, "USA", board(), hand)
        mismatch = board();mismatch["own_hand"] = [12]
        with self.assertRaises(EventError):prepare_event(68, "USA", mismatch, (68,))
        state = board("CSA")
        with self.assertRaises(EventError):prepare_event(68, "USA", state, (68,))
        state = board();state["phase"] = "attrition"
        with self.assertRaises(EventError):prepare_event(68, "USA", state, (68,))

    def test_preparation_cannot_peek_at_a_future_event_die(self):
        state = board("CSA");state["amphibious"] = 2
        with self.assertRaises(EventError):prepare_event(116, "CSA", state, (116,), {"die": 6})
        plan = prepare_event(116, "CSA", state, (116,))
        with self.assertRaises(EventError):apply_prepared_event(state, plan)
        low = resolve_event_roll(plan, 2); high = resolve_event_roll(plan, 3)
        self.assertEqual(apply_prepared_event(state, low)["amphibious"], 2)
        self.assertEqual(apply_prepared_event(state, high)["amphibious"], 1)
        self.assertEqual(low.disposition, "removed")
        with self.assertRaises(EventError):resolve_event_roll(low, 5)
        with self.assertRaises(EventError):resolve_event_roll(plan, 7)

    def test_zero_amphibious_modifier_reduction_has_no_effect(self):
        # Settled ruling: the modifier starts at zero (6.41) and has no negative values.
        plan = prepare_event(129, "CSA", board("CSA"), (129,))
        self.assertEqual([(e["before"], e["after"]) for e in plan.effects], [(0, 0)])
        plan = prepare_event(116, "CSA", board("CSA"), (116,))
        self.assertIsNone(plan.pending_randomness)
        self.assertEqual(plan.effects, ())
        state = board("CSA");state["amphibious"] = 1
        _, reduced = self.run_event(129, "CSA", state)
        self.assertEqual(reduced["amphibious"], 0)

    def test_stale_effect_rejected_atomically(self):
        state = board();plan = prepare_event(68, "USA", state, (68,))
        changed = deepcopy(state);changed["blockade"] = 1;before = deepcopy(changed)
        with self.assertRaises(EventError):apply_prepared_event(changed, plan)
        self.assertEqual(changed, before)
        self.assertEqual(state["blockade"], 0)

    def test_no_opponent_identity_or_future_deck_dependency(self):
        one = board();two = deepcopy(one)
        one["deck"] = {"hands": {"CSA": [1, 2, 3, 4]}, "draw_pile": [5, 6, 7]}
        two["deck"] = {"hands": {"CSA": [100, 101, 102, 103]}, "draw_pile": [130, 129, 128]}
        self.assertEqual(prepare_event(68, "USA", one, (68,)), prepare_event(68, "USA", two, (68,)))

    def test_coverage_never_calls_prepared_effects_complete_games(self):
        coverage = event_coverage()
        self.assertEqual(len(coverage["events"]), 130)
        self.assertEqual({r["number"] for r in coverage["events"]}, set(range(1, 131)))
        self.assertEqual(sum(coverage["counts"].values()), 130)
        byid = {r["number"]: r for r in coverage["events"]}
        self.assertEqual(coverage["counts"]["blocked"], 0)
        self.assertEqual(byid[14]["status"], "normal_event_adapter")
        self.assertEqual(byid[3]["status"], "normal_event_adapter")
        for n in (61, 81, 82, 69, 26, 124):self.assertEqual(byid[n]["status"], "normal_event_adapter")
        self.assertEqual(byid[83]["status"], "campaign_adapter")
        self.assertEqual(byid[130]["status"], "response_only")
        self.assertEqual(byid[94]["status"], "naval_event_adapter")
        persisted = json.loads((ROOT / "data/simulation/event_coverage.json").read_text())
        self.assertEqual(coverage, persisted)


if __name__ == "__main__":
    unittest.main(verbosity=2)
