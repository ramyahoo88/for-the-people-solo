"""Source-checked #93 naval EC in controlled positions, never pilot RNG."""
from copy import deepcopy
import json
import random
import unittest

from src.simulation.controller import initialize_dispatches, prepare_normal_dispatch
from src.simulation.graph import MapGraph
from src.simulation.planner import ActionProposal
from src.simulation.runner import attach_known_map_properties
from src.simulation.services import RulesServices
from src.simulation.state import new_1861_state, RulesBlocked


GRAPH = MapGraph.load()


def fixture(card=93, side="USA", *, enemy_hand=(), own_extra=()):
    """Real starting military inventory; explicitly declared fixture hands."""
    state = new_1861_state(2393)
    attach_known_map_properties(state, GRAPH)
    state.phase = "strategy"
    state.current_side = side
    for number in (card,) + tuple(enemy_hand) + tuple(own_extra):
        state.deck.draw_pile.remove(number)
    state.hands[side] = [card, *own_extra]
    state.hands["CSA" if side == "USA" else "USA"] = list(enemy_hand)
    initialize_dispatches(state)
    prepare_normal_dispatch(state)
    state.validate()
    services = RulesServices(state, GRAPH, local_connectivity_complete=True)
    services.enable_responses()
    return state, services


def proposal(card=93, side="USA", use="EC", origin="Washington, DC",
             destination="Fort Fisher", infantry=3, general=None):
    return ActionProposal("naval", side, card, use, "NAVAL", destination,
        {"origin": origin, "destination": destination, "infantry": infantry,
         "general": general})


def set_dice(state, values):
    """Install a declared test prefix and return its exact consumed state."""
    for seed in range(10000):
        rng = random.Random(seed)
        initial = rng.getstate()
        if tuple(rng.randint(1, 6) for _ in values) == tuple(values):
            state.dice_rng_state = initial
            return rng.getstate()
    raise AssertionError("No declared test dice prefix found")


class StrategyBoardNavalTests(unittest.TestCase):
    def test_operator_path_assault_pays_93_and_actual_two_dice_casualty(self):
        state, services = fixture(enemy_hand=(112,), own_extra=(15,))
        state.objectives["USA"] = {"target": "Fort Fisher", "plays_remaining": 2}
        state.objectives["CSA"] = {"target": "Washington, DC", "plays_remaining": 2}
        expected_rng = set_dice(state, (1, 1))
        before_total = state.total_infantry("USA")
        before_pc = {n: s.pc for n, s in state.spaces.items()}
        before_sw = deepcopy(state.sw)
        before_dispatch = deepcopy(state.dispatch_state)
        before_draws = state.deck.draws

        receipt = services.execute(proposal())

        detail = receipt.details["entries"][0]["details"]
        self.assertEqual(receipt.details["endpoint"], "Fort Fisher")
        self.assertEqual(receipt.details["plan"]["general"], None)
        self.assertEqual((receipt.details["plan"]["guns_bonus"],
                          receipt.details["plan"]["assault_bonus"]), (0, 0))
        self.assertEqual(detail["drm"]["amphibious_category"],
                         {"attacker": 0, "defender": 2, "net_capped": -2})
        self.assertEqual((detail["inputs"]["attacker_drm"],
                          detail["inputs"]["defender_drm"]), (4, 2))
        self.assertEqual(detail["rolls"],
                         [{"purpose": "battle", "attacker_die": 1, "defender_die": 1}])
        self.assertEqual(detail["casualties"]["USA"]["infantry_losses"], 1)
        self.assertEqual(state.dice_rng_state, expected_rng)
        self.assertEqual((state.spaces["Washington, DC"].infantry["USA"],
                          state.spaces["Fort Fisher"].infantry["USA"]), (2, 2))
        self.assertEqual(state.generals["McDowell"]["space"], "Washington, DC")
        self.assertEqual(state.total_infantry("USA"), before_total - 1)
        self.assertEqual({n: s.pc for n, s in state.spaces.items()}, before_pc)
        self.assertEqual(state.spaces["Fort Fisher"].control, "CSA")
        self.assertEqual(state.spaces["Wilmington, NC"].control, "CSA")
        self.assertEqual(state.sw, before_sw)
        self.assertEqual(state.deck.discard, [93])
        self.assertEqual(state.deck.removed, [])
        self.assertEqual(state.deck.resolving, [])
        self.assertEqual(state.hands, {"USA": [15], "CSA": [112]})
        self.assertEqual(state.deck.draws, before_draws)
        self.assertEqual(state.normal_round, {"USA": 1, "CSA": 0})
        self.assertEqual(state.strategy_round, 1)
        self.assertEqual(state.current_side, "CSA")
        self.assertEqual(state.objectives["USA"],
                         {"target": "Fort Fisher", "plays_remaining": 1})
        self.assertEqual(state.objectives["CSA"]["plays_remaining"], 2)
        self.assertEqual(json.dumps(state.dispatch_state, sort_keys=True),
                         json.dumps(before_dispatch, sort_keys=True))
        self.assertEqual(receipt.details["rolls"], [])
        self.assertEqual(len(receipt.details["responses"]), 3)
        self.assertTrue(all(not r["decisions"] for r in receipt.details["responses"]))
        self.assertEqual([(r["card"], r["use"]) for r in state.logs
                          if r.get("kind") == "normal"], [(93, "EC")])
        state.validate()

    def test_running_guns_keeps_93_ordinary_and_57_58_actual_bonus(self):
        # The same gun roll fails for #93 but succeeds for either admiral;
        # a real torpedo still subtracts one from the ordinary event's die.
        for card, die, torpedo, succeeds in ((93, 2, False, False),
                (57, 2, False, True), (58, 2, False, True),
                (93, 4, False, True), (93, 4, True, False)):
            with self.subTest(card=card, die=die, torpedo=torpedo):
                state, services = fixture(card)
                if torpedo:
                    state.spaces["Dover, TN"].naval_weapons = {"torpedoes": "CSA"}
                # Successful passage still exposes the real Nashville
                # interceptor; declare its failed roll as well.
                expected_rng = set_dice(state, (die, 6) if succeeds else (die,))
                before_total = state.total_infantry("USA")
                receipt = services.execute(proposal(card, origin="Cairo",
                    destination="Clarksville, TN", infantry=1))
                bonus = 2 if card in {57, 58} else 0
                self.assertEqual(receipt.details["plan"]["guns_bonus"], bonus)
                self.assertEqual(receipt.details["plan"]["assault_bonus"], bonus)
                self.assertEqual(receipt.details["rolls"], [{"purpose": "running_guns",
                    "space": "Dover, TN", "die": die,
                    "modifier": bonus - int(torpedo), "succeeded": succeeds}])
                self.assertEqual(state.dice_rng_state, expected_rng)
                self.assertEqual(state.spaces["Cairo"].infantry["USA"], int(not succeeds))
                self.assertEqual(state.spaces["Clarksville, TN"].infantry["USA"], int(succeeds))
                self.assertEqual(state.total_infantry("USA"), before_total)
                self.assertEqual(state.spaces["Clarksville, TN"].control, "CSA")
                self.assertEqual(state.deck.discard, [card])
                self.assertEqual(state.deck.removed, [])
                self.assertEqual(state.normal_round, {"USA": 1, "CSA": 0})

    def test_one_optional_general_and_actual_source_force_guards(self):
        state, services = fixture()
        before_rng = state.dice_rng_state
        services.execute(proposal(origin="Fort Monroe", destination="Annapolis",
                                  infantry=1, general="Butler"))
        self.assertEqual(state.generals["Butler"]["space"], "Annapolis")
        self.assertEqual(state.spaces["Annapolis"].infantry["USA"], 1)
        self.assertEqual(state.spaces["Fort Monroe"].infantry["USA"], 0)
        self.assertEqual(state.dice_rng_state, before_rng)

        for infantry, general, message in ((4, None, "1-3SP"),
                (3, "McDowell", "commander"), (1, "Butler", "source general")):
            with self.subTest(infantry=infantry, general=general):
                state, services = fixture()
                before = state.canonical_hash()
                with self.assertRaisesRegex(ValueError, message):
                    services.execute(proposal(infantry=infantry, general=general))
                self.assertEqual(state.canonical_hash(), before)

        # A subordinate whose departure removes the actual second-in-command
        # remains protected even though this event permits one general.
        state, services = fixture()
        state.generals["Burnside"].update(status="map", space="Washington, DC", revealed=True)
        state.spaces["Washington, DC"].generals.append("Burnside")
        state.armies["Army of the Potomac"]["subordinates"].append("Burnside")
        state.validate()
        before = state.canonical_hash()
        with self.assertRaisesRegex(ValueError, "second-in-command"):
            services.execute(proposal(infantry=1, general="Burnside"))
        self.assertEqual(state.canonical_hash(), before)

    def test_actual_payment_side_and_other_event_boundaries(self):
        for held, side, use, expected, message in (
                (93, "CSA", "EC", RulesBlocked, "printed exceptions"),
                (12, "USA", "EC", ValueError, "held Strategy card"),
                (93, "USA", "OC", ValueError, "3OC"),
                (59, "USA", "EC", RulesBlocked, "printed exceptions")):
            with self.subTest(held=held, side=side, use=use):
                state, services = fixture(held, side)
                card = 93 if held == 12 else held
                before = state.canonical_hash()
                with self.assertRaisesRegex(expected, message):
                    services.execute(proposal(card, side, use))
                self.assertEqual(state.canonical_hash(), before)

    def test_the_other_three_strategy_board_cards_buy_the_same_naval_move(self):
        # #93-#96 are four identical Strategy Board cards (2006 card list).
        for card in (94, 95, 96):
            with self.subTest(card=card):
                state, services = fixture(card)
                set_dice(state, (6, 1))
                services.execute(proposal(card))
                self.assertIn(card, state.deck.discard)
                self.assertEqual(state.normal_round["USA"], 1)

    def test_real_battle_response_is_paid_and_missing_response_rolls_back(self):
        state, services = fixture(enemy_hand=(28,))
        expected_rng = set_dice(state, (1, 1))
        receipt = services.execute(proposal())
        detail = receipt.details["entries"][0]["details"]
        decisions = [d for r in receipt.details["responses"] for d in r["decisions"]]
        self.assertIn({"action": "battle_card", "side": "CSA", "card": 28}, decisions)
        self.assertEqual(detail["drm"]["CSA"]["parts"]["event"], 2)
        self.assertEqual(state.deck.discard, [28, 93])
        self.assertEqual(state.deck.removed, [])
        self.assertEqual(state.normal_round, {"USA": 1, "CSA": 0})
        self.assertEqual(state.strategy_round, 1)
        self.assertEqual(state.dice_rng_state, expected_rng)
        self.assertEqual([(r["side"], r["card"]) for r in state.logs
                          if r.get("kind") == "response"], [("CSA", 28)])

        state, services = fixture()
        services.response_policy = None
        before = state.canonical_hash()
        with self.assertRaises(RulesBlocked) as caught:
            services.execute(proposal())
        self.assertEqual(caught.exception.subsystem, "naval_responses")
        self.assertEqual(state.canonical_hash(), before)


if __name__ == "__main__":
    unittest.main()
