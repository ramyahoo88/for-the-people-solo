"""Bounded real-state/card-driver integration, not whole-game playtesting."""
from copy import deepcopy
from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.simulation.events import EventError, UnsupportedEvent
from src.simulation.event_adapter import play_normal_event
from src.simulation.state import RulesBlocked, new_1861_state
from src.simulation.turns import TurnDriver


def fixed_deal(seed=7, usa=(68, 67, 10, 18), csa=(12, 32, 52, 77), *, first="USA", campaign=None, scenario="1861"):
    """Construct actual disjoint hands without adding/deleting any of130 cards.

    This is a declared controlled deal, not a random game sample or full prior
    history. Other board pieces are the exact section2 starting state.
    """
    if len(set(usa + csa)) != len(usa + csa):
        raise ValueError("Controlled deal must use distinct real cards")
    state = new_1861_state(seed, scenario=scenario)
    dealt = set(usa + csa)
    state.deck.draw_pile = [n for n in state.deck.draw_pile if n not in dealt]
    state.deck.hands = {"USA": list(usa), "CSA": list(csa)}
    state.deck.draws = len(dealt)
    state.phase = "initiative"
    driver = TurnDriver(state)
    driver.choose_first(first, campaign_card=campaign)
    state.validate()
    return state, driver


class EventAdapterTests(unittest.TestCase):
    def test_two_real_alternations_pay_cards_and_preserve_sp(self):
        state, driver = fixed_deal()
        totals = {s: state.total_infantry(s) for s in ("USA", "CSA")}
        draws, draw_pile = state.deck.draws, state.deck.draw_pile[:]
        first = play_normal_event(driver, "USA", 68)
        self.assertEqual(state.blockade, 1)
        self.assertEqual(state.deck.removed, [68])
        self.assertEqual(state.deck.discard, [])
        self.assertEqual(state.hands["USA"], [67, 10, 18])
        self.assertEqual(state.current_side, "CSA")
        self.assertEqual(first.details["card_disposition"], "removed")
        second = play_normal_event(driver, "CSA", 12)
        self.assertEqual(state.sw["USA"], {"value": 97, "direction": "-"})
        self.assertEqual(state.deck.discard, [12])
        self.assertEqual(state.current_side, "USA")
        self.assertEqual(second.details["card_disposition"], "discard")
        third = play_normal_event(driver, "USA", 67)
        self.assertEqual(state.amphibious, 2)
        self.assertEqual(state.deck.discard, [12, 67])
        self.assertEqual(state.current_side, "CSA")
        self.assertEqual(state.normal_round, {"USA": 2, "CSA": 1})
        self.assertEqual(state.strategy_round, 3)
        self.assertEqual(state.deck.resolving, [])
        self.assertEqual((state.deck.draws, state.deck.draw_pile), (draws, draw_pile))
        self.assertEqual({s: state.total_infantry(s) for s in totals}, totals)
        self.assertEqual(third.details["checkpoint_status"], "1861_13.2_end_turn_scoring_pending")
        self.assertFalse(state.game_over)
        state.validate()

    def test_unsupported_additional_effect_cannot_be_dropped(self):
        state, driver = fixed_deal(usa=(61, 67, 10, 18))
        before = state.canonical_hash()
        with self.assertRaises(UnsupportedEvent):play_normal_event(driver, "USA", 61)
        self.assertEqual(state.canonical_hash(), before)
        self.assertEqual(state.blockade, 0)
        self.assertIn(61, state.hands["USA"])

    def test_wrong_actor_phase_and_unimplemented_oc_are_atomic(self):
        state, driver = fixed_deal()
        before = state.canonical_hash()
        with self.assertRaises(EventError):play_normal_event(driver, "CSA", 32)
        self.assertEqual(state.canonical_hash(), before)
        with self.assertRaises(RulesBlocked):play_normal_event(driver, "USA", 68, use="OC")
        self.assertEqual(state.canonical_hash(), before)
        state.phase = "attrition"
        before = state.canonical_hash()
        with self.assertRaises(EventError):play_normal_event(driver, "USA", 68)
        self.assertEqual(state.canonical_hash(), before)

    def test_missing_real_card_cannot_be_paid(self):
        state, driver = fixed_deal()
        before = state.canonical_hash()
        with self.assertRaises(EventError):play_normal_event(driver, "USA", 127)
        self.assertEqual(state.canonical_hash(), before)

    def test_driver_mandatory_ep_precedence_not_bypassed(self):
        state, driver = fixed_deal(usa=(81, 68, 67, 10))
        state.ep_qualified_while_held = True  # Supplied actual-battle history flag.
        before = state.canonical_hash()
        with self.assertRaises(ValueError):play_normal_event(driver, "USA", 68)
        self.assertEqual(state.canonical_hash(), before)
        self.assertEqual(state.blockade, 0)

    def test_committed_campaign_cannot_be_replaced_with_easy_event(self):
        state, driver = fixed_deal(csa=(85, 12, 32, 116), first="CSA", campaign=85)
        before = state.canonical_hash()
        with self.assertRaises(ValueError):play_normal_event(driver, "CSA", 12)
        self.assertEqual(state.canonical_hash(), before)
        self.assertEqual(state.initiative_campaign, 85)

    def test_event116_die_occurs_after_reservation_and_replays(self):
        state, driver = fixed_deal(usa=(67, 68, 10, 18), csa=(116, 12, 32, 52))
        play_normal_event(driver, "USA", 67)  # Real event creates actual level2.
        clone = state.clone()
        self.assertNotIn("dice_rng_state", state.public_view("CSA"))
        expected = random.Random();expected.setstate(state.dice_rng_state)
        actual_die = expected.randint(1, 6)
        old_rng = state.dice_rng_state
        from src.simulation.event_adapter import apply_prepared_event as real_apply
        observed = []
        def paid_application(public_view, plan):
            self.assertNotIn(116, public_view["own_hand"])
            self.assertEqual(public_view["resolving_cards"], [{"card": 116, "side": "CSA", "use": "EC", "kind": "normal"}])
            self.assertIsNotNone(plan.resolution)
            observed.append(plan.resolution["die"])
            return real_apply(public_view, plan)
        with patch("src.simulation.event_adapter.apply_prepared_event", side_effect=paid_application):
            result = play_normal_event(driver, "CSA", 116)
        self.assertEqual(observed, [actual_die])
        result2 = play_normal_event(TurnDriver(clone), "CSA", 116)
        resolution = result.details["event_plan"]["resolution"]
        self.assertEqual(resolution["die"], actual_die)
        self.assertEqual(state.amphibious, 1 if actual_die > 2 else 2)
        self.assertNotEqual(state.dice_rng_state, old_rng)
        self.assertEqual(state.dice_rng_state, expected.getstate())
        self.assertIn(116, state.deck.removed)
        self.assertNotIn(116, state.hands["CSA"])
        self.assertEqual(state.canonical_hash(), clone.canonical_hash())
        self.assertEqual(result.details, result2.details)

    def test_future_die_input_is_refused_without_consuming_anything(self):
        state, driver = fixed_deal(usa=(67, 68, 10, 18), csa=(116, 12, 32, 52))
        play_normal_event(driver, "USA", 67)
        before = state.canonical_hash()
        with self.assertRaises(EventError):play_normal_event(driver, "CSA", 116, {"die": 6})
        self.assertEqual(state.canonical_hash(), before)

    def test_failed_effect_rolls_back_card_board_log_and_rng(self):
        state, driver = fixed_deal(usa=(67, 68, 10, 18), csa=(116, 12, 32, 52))
        play_normal_event(driver, "USA", 67)
        before = state.to_dict();before_hash = state.canonical_hash()
        # The failure is deliberately after #116 has drawn inside the work clone.
        with patch("src.simulation.event_adapter.apply_prepared_event",
                   side_effect=RulesBlocked("Injected post-roll effect failure", subsystem="test")) as apply:
            with self.assertRaises(RulesBlocked):play_normal_event(driver, "CSA", 116)
            self.assertEqual(apply.call_count, 1)
        self.assertEqual(state.canonical_hash(), before_hash)
        self.assertEqual(state.to_dict(), before)
        self.assertIn(116, state.hands["CSA"])
        self.assertEqual(state.deck.resolving, [])

    def test_partial_other_faction_branch_blocks_atomically(self):
        state, driver = fixed_deal(usa=(68, 67, 10, 18), csa=(26, 12, 32, 52))
        play_normal_event(driver, "USA", 68)
        before = state.canonical_hash()
        with self.assertRaises(UnsupportedEvent):play_normal_event(driver, "CSA", 26)
        self.assertEqual(state.canonical_hash(), before)

    def test_actual_union_cotton_branch_pays_removed_card_without_sp(self):
        state, driver = fixed_deal(usa=(26, 68, 10, 18))
        before = {s: state.total_infantry(s) for s in ("USA", "CSA")}
        result = play_normal_event(driver, "USA", 26)
        self.assertEqual(state.sw["CSA"], {"value": 95, "direction": "-"})
        self.assertEqual(state.deck.removed, [26])
        self.assertEqual({s: state.total_infantry(s) for s in before}, before)
        self.assertEqual(state.normal_round, {"USA": 1, "CSA": 0})
        self.assertEqual(result.details["event_plan"]["card_number"], 26)

    def test_campaign_actual_sw_event_pays_then_ends_without_next_side(self):
        state, driver = fixed_deal(usa=(18, 68, 67, 10), scenario="campaign")
        state.sw["CSA"] = {"value": 1, "direction": "-"}
        before_draws = state.deck.draws
        receipt = play_normal_event(driver, "USA", 18)
        self.assertEqual(state.sw["CSA"], {"value": -1, "direction": "-"})
        self.assertTrue(state.game_over)
        self.assertEqual(state.result["winner"], "USA")
        self.assertEqual((state.result["rule"], state.result["checkpoint"]), ("17.21", "after_effect"))
        self.assertEqual(state.phase, "game_over")
        self.assertIsNone(state.current_side)
        self.assertEqual(state.hands["USA"], [68, 67, 10])
        self.assertEqual(state.hands["CSA"], [12, 32, 52, 77])
        self.assertEqual(state.deck.discard, [18])
        self.assertEqual(state.deck.removed, [])
        self.assertEqual(state.deck.resolving, [])
        self.assertEqual(state.deck.draws, before_draws)
        self.assertEqual(state.normal_round, {"USA": 1, "CSA": 0})
        self.assertEqual(state.strategy_round, 1)
        self.assertEqual(receipt.details["checkpoint_status"], "campaign_17.21_instant_sw_terminal")
        self.assertEqual(receipt.details["terminal_result"], state.result)
        state.validate()
        terminal_hash = state.canonical_hash()
        with self.assertRaises(RulesBlocked):play_normal_event(driver, "CSA", 32)
        self.assertEqual(state.canonical_hash(), terminal_hash)

    def test_short1861_same_sw_event_waits_for_actual_scenario_ending(self):
        state, driver = fixed_deal(usa=(18, 68, 67, 10), scenario="1861")
        state.sw["CSA"] = {"value": 1, "direction": "-"}
        receipt = play_normal_event(driver, "USA", 18)
        self.assertEqual(state.sw["CSA"], {"value": -1, "direction": "-"})
        self.assertFalse(state.game_over)
        self.assertIsNone(state.result)
        self.assertEqual((state.phase, state.current_side), ("strategy", "CSA"))
        self.assertEqual(state.deck.discard, [18])
        self.assertEqual(receipt.details["checkpoint_status"], "1861_13.2_end_turn_scoring_pending")
        self.assertIsNone(receipt.details["terminal_result"])
        state.validate()

    def test_preexisting_campaign_terminal_cannot_receive_healing_event(self):
        state, driver = fixed_deal(scenario="campaign")
        state.sw["CSA"] = {"value": 0, "direction": "-"}
        before = state.canonical_hash()
        with self.assertRaises(RulesBlocked) as blocked:play_normal_event(driver, "USA", 68)
        self.assertEqual(blocked.exception.subsystem, "victory_checkpoint")
        self.assertEqual(state.canonical_hash(), before)

    def test_ended_game_cannot_receive_another_card(self):
        state, driver = fixed_deal()
        state.game_over = True
        before = state.canonical_hash()
        with self.assertRaises(RulesBlocked):play_normal_event(driver, "USA", 68)
        self.assertEqual(state.canonical_hash(), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
