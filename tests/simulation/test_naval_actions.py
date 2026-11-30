"""Paid naval operations in controlled source-rule positions; no game samples."""
import random
import unittest

from src.simulation.graph import MapGraph
from src.simulation.naval_actions import prepare_naval_move, play_prepared_naval_move
from src.simulation.runner import attach_known_map_properties
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.turns import TurnDriver
from src.simulation.supply import SupplyResolver
from src.simulation.naval import NavalResolver
from src.simulation.responses import MoveWindow, response_options, apply_response


def fixture(card=12, side="USA"):
    state = new_1861_state(57)
    enemy = "CSA" if side == "USA" else "USA"
    #This declared fixture removes opposing generals to prove that no public
    #interception force exists. Enemy garrisons and normal source rules remain.
    for g, raw in state.generals.items():
        if raw["side"] == enemy and raw.get("space"):
            state.spaces[raw["space"]].generals.remove(g)
            raw.update(status="future", space=None, revealed=False)
    for name, army in list(state.armies.items()):
        if army["side"] == enemy:
            state.spaces[army["space"]].army = None
            del state.armies[name]
    state.deck.draw_pile.remove(card)
    state.deck.hands[side] = [card]
    state.phase = "strategy"
    state.current_side = side
    graph = MapGraph.load()
    attach_known_map_properties(state, graph)
    state.validate()
    return state, TurnDriver(state), graph


def quiet(work, formation, origin, destination, edge, context):
    enemy = "CSA" if formation["side"] == "USA" else "USA"
    window = MoveWindow(context["move_id"], formation["side"], context["stage"],
                        "naval", context["activation_card"], context["activation_use"],
                        commander=formation["commander"], origin=origin, destination=destination,
                        attacker_formation=formation)
    if response_options(work.public_view(enemy), enemy, window):
        raise RulesBlocked("Test provider has no choice for a real held response", subsystem="test_response")
    if any(g["side"] == enemy and g.get("space") for g in work.generals.values()):
        raise RulesBlocked("Test provider has no potential interceptor assessment", subsystem="test_response")
    return {"implemented": True, "source_sections": ["4.25", "5.81", "6.52", "7.2"],
            "stage": context["stage"],
            "evidence": "Actual opposing policy view offers no response in this window and no opposing general/Army/cavalry exists anywhere in this controlled fixture"}


def dice(*values):
    for seed in range(200000):
        r = random.Random(seed)
        if tuple(r.randint(1, 6) for _ in values) == values:
            return random.Random(seed).getstate()
    raise AssertionError("No requested dice sequence found")


def live_loc(graph):
    def query(work, side, name, excluded_space=None):
        return SupplyResolver(work, graph, NavalResolver(work, graph)).loc(side, name, excluded_space=excluded_space)
    return query


class NavalActionTests(unittest.TestCase):
    def add_monroe_infantry(self, state, number=1):
        state.spaces["Washington, DC"].infantry["USA"] -= number
        state.spaces["Fort Monroe"].infantry["USA"] += number

    def test_unopposed_port_move_pays_one_card_and_changes_no_pc_sw(self):
        s, driver, graph = fixture()
        total = s.total_infantry("USA")
        pcs = {n: v.pc for n, v in s.spaces.items()}
        sw = {k: dict(v) for k, v in s.sw.items()}
        plan = prepare_naval_move(s, graph, "USA", 12, "Fort Monroe", "Annapolis", 1)
        receipt = play_prepared_naval_move(driver, graph, plan, response=quiet)
        self.assertEqual((0, 1), (s.spaces["Fort Monroe"].infantry["USA"], s.spaces["Annapolis"].infantry["USA"]))
        self.assertEqual(s.spaces["Fort Monroe"].generals, ["Butler"])
        self.assertEqual(s.total_infantry("USA"), total)
        self.assertEqual({n: v.pc for n, v in s.spaces.items()}, pcs)
        self.assertEqual(s.sw, sw)
        self.assertEqual(s.deck.discard, [12])
        self.assertEqual(s.normal_round["USA"], 1)
        self.assertEqual([x["stage"] for x in receipt.details["responses"]], ["activation", "entry"])

    def test_ordinary3oc_fisher_two_sp_actual_crt_loss_no_free_pc(self):
        s, driver, graph = fixture()
        self.add_monroe_infantry(s)
        s.dice_rng_state = dice(1, 1)
        total = s.total_infantry("USA")
        sw = {k: dict(v) for k, v in s.sw.items()}
        plan = prepare_naval_move(s, graph, "USA", 12, "Fort Monroe", "Fort Fisher", 2)
        receipt = play_prepared_naval_move(driver, graph, plan, live_loc(graph), response=quiet)
        self.assertEqual(s.spaces["Fort Fisher"].infantry["USA"], 1)
        self.assertEqual(s.spaces["Fort Fisher"].control, "CSA")
        self.assertEqual(s.spaces["Wilmington, NC"].control, "CSA")
        self.assertEqual(s.sw, sw)
        self.assertEqual(s.total_infantry("USA"), total - 1)
        self.assertEqual(receipt.details["entries"][0]["details"]["drm"]["amphibious_category"]["net_capped"], -2)
        s.validate()

    def test_actual_porter_ec_benefit_and_normal_disposition(self):
        s, driver, graph = fixture(card=58)
        self.add_monroe_infantry(s)
        s.dice_rng_state = dice(1, 1)
        plan = prepare_naval_move(s, graph, "USA", 58, "Fort Monroe", "Fort Fisher", 2, use="EC")
        receipt = play_prepared_naval_move(driver, graph, plan, live_loc(graph), response=quiet)
        self.assertEqual(s.spaces["Fort Fisher"].infantry["USA"], 2)
        self.assertEqual(s.deck.discard, [58])
        self.assertEqual(s.deck.removed, [])
        self.assertEqual(receipt.details["entries"][0]["details"]["drm"]["amphibious_category"]["net_capped"], 0)
        self.assertEqual(s.spaces["Fort Fisher"].control, "CSA")

    def test_running_guns_failure_consumes_card_no_sp_loss_or_entry(self):
        s, driver, graph = fixture()
        s.dice_rng_state = dice(1)
        total = s.total_infantry("USA")
        plan = prepare_naval_move(s, graph, "USA", 12, "Cairo", "Clarksville, TN", 1)
        receipt = play_prepared_naval_move(driver, graph, plan, response=quiet)
        self.assertEqual(receipt.details["stopped"], "running_guns_failed")
        self.assertEqual(s.spaces["Cairo"].infantry["USA"], 1)
        self.assertEqual(s.spaces["Clarksville, TN"].infantry["USA"], 0)
        self.assertEqual(s.total_infantry("USA"), total)
        self.assertEqual(s.deck.discard, [12])
        self.assertEqual([x["stage"] for x in receipt.details["responses"]], ["activation"])

    def test_running_guns_success_uses_actual_live_torpedo_and_porter_bonus(self):
        for die, expected in ((2, False), (3, True)):
            with self.subTest(die=die):
                s, driver, graph = fixture(card=58)
                s.spaces["Dover, TN"].naval_weapons = {"torpedoes": "CSA"}
                s.dice_rng_state = dice(die)
                plan = prepare_naval_move(s, graph, "USA", 58, "Cairo", "Clarksville, TN", 1, use="EC")
                receipt = play_prepared_naval_move(driver, graph, plan, response=quiet)
                self.assertEqual(receipt.details["rolls"][0]["modifier"], 1)
                self.assertEqual(receipt.details["rolls"][0]["succeeded"], expected)
                self.assertEqual(s.spaces["Clarksville, TN"].infantry["USA"], int(expected))
                self.assertEqual(s.spaces["Clarksville, TN"].control, "CSA")

    def test_one_sp_fisher_assault_can_fail_no_automatic_fort_capture(self):
        s, driver, graph = fixture()
        s.dice_rng_state = dice(1, 6)
        plan = prepare_naval_move(s, graph, "USA", 12, "Fort Monroe", "Fort Fisher", 1)
        receipt = play_prepared_naval_move(driver, graph, plan, live_loc(graph), response=quiet)
        self.assertEqual(s.spaces["Fort Fisher"].infantry["USA"], 0)
        self.assertEqual(s.spaces["Fort Fisher"].control, "CSA")
        self.assertEqual(s.total_infantry("USA"), 18)
        self.assertEqual(receipt.details["entries"][0]["details"]["occupation"], "defender")

    def test_empty_counter_fort_removed_only_after_won_real_amphibious(self):
        s, driver, graph = fixture()
        s.spaces["Dover, TN"].infantry["CSA"] = 0
        s.spaces["Washington, DC"].infantry["USA"] -= 1
        s.spaces["Cairo"].infantry["USA"] += 1
        s.dice_rng_state = dice(1, 1)
        plan = prepare_naval_move(s, graph, "USA", 12, "Cairo", "Dover, TN", 2)
        play_prepared_naval_move(driver, graph, plan, live_loc(graph), response=quiet)
        self.assertEqual(s.spaces["Dover, TN"].infantry["USA"], 1)
        self.assertIsNone(s.spaces["Dover, TN"].fort)
        self.assertEqual(s.spaces["Dover, TN"].control, "CSA")
        self.assertEqual(s.sw["USA"], {"value": 103, "direction": "+"})
        self.assertEqual(s.sw["CSA"], {"value": 96, "direction": "-"})
        self.assertEqual(s.fort_return_track, [{"side": "CSA", "return_turn": 2}])

    def test_empty_counter_fort_capture_qualifies_actually_held_ep(self):
        s, driver, graph = fixture()
        s.deck.draw_pile.remove(81)
        s.hands["CSA"].append(81)
        s.spaces["Dover, TN"].infantry["CSA"] = 0
        s.spaces["Washington, DC"].infantry["USA"] -= 1
        s.spaces["Cairo"].infantry["USA"] += 1
        s.dice_rng_state = dice(1, 1)
        plan = prepare_naval_move(s, graph, "USA", 12, "Cairo", "Dover, TN", 2)
        play_prepared_naval_move(driver, graph, plan, live_loc(graph), response=quiet)
        self.assertTrue(s.ep_qualified_while_held)
        self.assertIn(81, s.hands["CSA"])

    def test_severe_storms_actual_paid_interrupt_cancels_ordinary_naval(self):
        s, driver, graph = fixture()
        s.deck.draw_pile.remove(112)
        s.hands["CSA"].append(112)
        before_sp = {n: dict(v.infantry) for n, v in s.spaces.items()}
        before_rng = s.dice_rng_state
        def storm(work, formation, origin, destination, edge, context):
            window = MoveWindow(context["move_id"], "USA", context["stage"], "naval",
                                context["activation_card"], context["activation_use"],
                                origin=origin, destination=destination, attacker_formation=formation)
            options = response_options(work.public_view("CSA"), "CSA", window)
            option = next(o for o in options if o.card_number == 112)
            result = apply_response(TurnDriver(work), "CSA", option, window)
            return {"implemented": True, "source_sections": ["4.25", "card112"],
                    "cancelled": result.cancelled, "paid_response": result.card_number}
        plan = prepare_naval_move(s, graph, "USA", 12, "Cairo", "Clarksville, TN", 1)
        receipt = play_prepared_naval_move(driver, graph, plan, response=storm)
        self.assertEqual(receipt.details["stopped"], "response_cancelled")
        self.assertEqual({n: dict(v.infantry) for n, v in s.spaces.items()}, before_sp)
        self.assertEqual(s.dice_rng_state, before_rng)
        self.assertEqual(s.deck.discard, [12])
        self.assertEqual(s.deck.removed, [112])
        self.assertEqual(s.normal_round, {"USA": 1, "CSA": 0})

    def test_severe_storms_cannot_cancel_porter_event_naval(self):
        s, driver, graph = fixture(card=58)
        s.deck.draw_pile.remove(112)
        s.hands["CSA"].append(112)
        plan = prepare_naval_move(s, graph, "USA", 58, "Fort Monroe", "Annapolis", 1, use="EC")
        play_prepared_naval_move(driver, graph, plan, response=quiet)
        self.assertEqual(s.spaces["Annapolis"].infantry["USA"], 1)
        self.assertIn(112, s.hands["CSA"])

    def test_no_response_provider_rolls_back_payment_and_rng(self):
        s, driver, graph = fixture()
        plan = prepare_naval_move(s, graph, "USA", 12, "Cairo", "Clarksville, TN", 1)
        before = s.to_dict()
        with self.assertRaises(RulesBlocked):
            play_prepared_naval_move(driver, graph, plan)
        self.assertEqual(s.to_dict(), before)

    def test_missing_battle_loc_after_guns_rolls_back_everything(self):
        s, driver, graph = fixture()
        s.dice_rng_state = dice(6, 1, 1)
        plan = prepare_naval_move(s, graph, "USA", 12, "Cairo", "Nashville", 1)
        before = s.to_dict()
        with self.assertRaises(RulesBlocked):
            play_prepared_naval_move(driver, graph, plan, response=quiet)
        self.assertEqual(s.to_dict(), before)

    def test_ordinary_card_size_source_general_and_army_detachment_limits(self):
        s, driver, graph = fixture(card=15)
        with self.assertRaises(ValueError):
            prepare_naval_move(s, graph, "USA", 15, "Fort Monroe", "Annapolis", 1)
        s, driver, graph = fixture()
        with self.assertRaises(ValueError):
            prepare_naval_move(s, graph, "USA", 12, "Washington, DC", "Fort Fisher", 4)
        with self.assertRaises(ValueError):
            prepare_naval_move(s, graph, "USA", 12, "Washington, DC", "Fort Fisher", 3, general="McDowell")
        with self.assertRaises(ValueError):
            prepare_naval_move(s, graph, "USA", 12, "Frederick", "Fort Fisher", 1, general="Butler")

    def test_source_fort_allows_zero_remaining_sp_with_general(self):
        s, driver, graph = fixture()
        plan = prepare_naval_move(s, graph, "USA", 12, "Fort Monroe", "Annapolis", 1)
        play_prepared_naval_move(driver, graph, plan, response=quiet)
        self.assertEqual(s.generals["Butler"]["space"], "Fort Monroe")
        self.assertEqual(s.spaces["Fort Monroe"].infantry["USA"], 0)

    def test_csa_one_sp_any_oc_moves_without_general(self):
        s, driver, graph = fixture(card=15, side="CSA")
        before = s.total_infantry("CSA")
        plan = prepare_naval_move(s, graph, "CSA", 15, "Dover, TN", "Nashville", 1)
        play_prepared_naval_move(driver, graph, plan, response=quiet)
        self.assertEqual(s.spaces["Nashville"].infantry["CSA"], 2)
        self.assertEqual(s.spaces["Dover, TN"].infantry["CSA"], 0)
        self.assertEqual(s.total_infantry("CSA"), before)
        self.assertEqual(s.deck.discard, [15])

    def test_farragut_passes_one_ungarrisoned_fort_and_runs_guns_at_plus_two(self):
        # #59: +2 to running the guns (not Porter's +2 assault), and one
        # ungarrisoned fort may be passed without running the guns.
        s, driver, graph = fixture(card=59)
        s.spaces["Fort Sumter"].infantry["CSA"] = 0
        plan = prepare_naval_move(s, graph, "USA", 59, "Fort Monroe", "Charleston, SC", 1, use="EC")
        self.assertEqual((plan.guns_bonus, plan.assault_bonus), (2, 0))
        self.assertEqual(plan.route.free_pass, ("Fort Sumter",))
        board, driver, graph = fixture(card=93)
        board.spaces["Fort Sumter"].infantry["CSA"] = 0
        with self.assertRaises(ValueError):
            prepare_naval_move(board, graph, "USA", 93, "Fort Monroe", "Charleston, SC", 1, use="EC")

    def test_union_infantry_and_a_cavalry_brigade_sail_together_under_the_default_commander(self):
        s, driver, graph = fixture()
        monroe = s.spaces["Fort Monroe"]
        name = next(g for g, x in sorted(s.generals.items()) if x["side"] == "USA" and x["cavalry"] and not x.get("space"))
        s.generals[name].update(status="map", space="Fort Monroe", revealed=True)
        monroe.generals.append(name)
        monroe.cavalry.append(name)
        s.cavalry[name] = {"side": "USA", "space": "Fort Monroe", "general": name, "sp": 1}
        monroe.infantry["USA"] = max(monroe.infantry["USA"], 3)
        s.validate()
        plan = prepare_naval_move(s, graph, "USA", 12, "Fort Monroe", "Annapolis", 2, cavalry=name)
        f = plan.formation()
        self.assertEqual((f["kind"], f["commander"], f["infantry"], f["cavalry"]), ("CORPS", None, 2, (name,)))
        play_prepared_naval_move(driver, graph, plan, response=quiet)
        self.assertIn(name, s.spaces["Annapolis"].cavalry)
        with self.assertRaises(ValueError):   # 2 infantry + brigade + a regular general: two generals
            prepare_naval_move(s, graph, "USA", 12, "Annapolis", "Fort Monroe", 2, cavalry=name, general="Butler")

    def test_stale_prepared_naval_plan_cannot_commit(self):
        s, driver, graph = fixture()
        plan = prepare_naval_move(s, graph, "USA", 12, "Fort Monroe", "Annapolis", 1)
        s.amphibious += 1
        before = s.to_dict()
        with self.assertRaises(RulesBlocked):
            play_prepared_naval_move(driver, graph, plan, response=quiet)
        self.assertEqual(s.to_dict(), before)

    def test_regular_naval_detachment_from_army_with_unrated_cavalry(self):
        s, driver, graph = fixture()
        for name in ('Burnside','Sherman','Pleasonton'):
            s.generals[name].update(status='map',space='Washington, DC',revealed=True)
            s.spaces['Washington, DC'].generals.append(name)
        s.spaces['Washington, DC'].infantry['USA']-=1
        s.spaces['Washington, DC'].cavalry=['Pleasonton']
        s.cavalry['Pleasonton']={'side':'USA','space':'Washington, DC','sp':1,'general':'Pleasonton'}
        s.armies['Army of the Potomac']['subordinates']=['Burnside','Sherman','Pleasonton']
        s.armies['Army of the Potomac']['cavalry']=['Pleasonton']
        s.validate()
        plan=prepare_naval_move(s,graph,'USA',12,'Washington, DC','Annapolis',1,general='Sherman')
        play_prepared_naval_move(driver,graph,plan,response=quiet)
        self.assertEqual(s.generals['Sherman']['space'],'Annapolis')
        self.assertNotIn('Sherman',s.armies['Army of the Potomac']['subordinates'])
        self.assertEqual(s.generals['Burnside']['space'],'Washington, DC')
        self.assertEqual(s.cavalry['Pleasonton']['space'],'Washington, DC')
        s.validate()


if __name__ == "__main__":
    unittest.main()
