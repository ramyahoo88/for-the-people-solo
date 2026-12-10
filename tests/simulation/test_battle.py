"""Actual source examples and boundary transactions for the battle adapter."""
import random
import unittest

from src.simulation.battle import (prepare_land_battle, resolve_land_battle,
    resolve_amphibious_battle, remove_destroyed_force, apply_force_loss)
from src.simulation.graph import MapGraph
from src.simulation.runner import attach_known_map_properties
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.responses import RetreatCandidate, RetreatChoices, BattleResponseEffects


def clear_board(seed=1):
    state = new_1861_state(seed)
    for space in state.spaces.values():
        space.infantry = {"USA": 0, "CSA": 0}
        space.generals = []
        space.army = None
    for general in state.generals.values():
        general.update(status="future", space=None, revealed=False)
    state.armies = {}
    state.cavalry = {}
    attach_known_map_properties(state, MapGraph.load())
    state.phase = "strategy"
    state.current_side = "USA"
    return state


def put(state, side, space, infantry, generals=(), *, army=None, commander=None,
        cavalry=(), elite=0):
    state.spaces[space].infantry[side] += infantry
    state.spaces[space].pc = side
    for name in generals:
        state.generals[name].update(status="map", space=space, revealed=True)
        state.spaces[space].generals.append(name)
    for name in cavalry:
        if name not in state.spaces[space].generals:
            state.generals[name].update(status="map", space=space, revealed=True)
            state.spaces[space].generals.append(name)
        state.cavalry[name] = {"side": side, "space": space, "sp": 1, "general": name}
        state.spaces[space].cavalry.append(name)
    all_generals = tuple(generals) + tuple(g for g in cavalry if g not in generals)
    if army:
        state.armies[army] = {"side": side, "space": space, "commander": commander,
            "subordinates": [g for g in all_generals if g != commander],
            "cavalry": list(cavalry), "elite": elite}
        state.spaces[space].army = army
    return {"kind": "ARMY" if army else "CORPS" if all_generals else "DIVISION",
            "side": side, "space": space, "infantry": infantry,
            "generals": all_generals, "cavalry": tuple(cavalry), "army": army,
            "commander": commander or (all_generals[0] if all_generals else None), "elite": elite}


def supply_context(state, **extra):
    return {"battle_supply": {"USA": True, "CSA": True},
            "supply_evidence": {s: {"source": "independently stated test LOC", "state": state.canonical_hash()} for s in ("USA", "CSA")}, **extra}


def roll_seed(a, d, *later):
    for seed in range(100000):
        rng = random.Random(seed)
        values = [rng.randint(1, 6) for _ in range(2 + len(later))]
        if values == [a, d, *later]:
            return seed
    raise AssertionError("No requested deterministic dice stream found")


class BoardBattleTests(unittest.TestCase):
    def retreat_one(self, destination):
        def provider(work, side, battle_space, origin):
            c = RetreatCandidate(destination, "manually-reviewed-edge", "land", 1, side, True, False)
            return RetreatChoices(side, battle_space, origin, work.canonical_hash(), (c,))
        return provider

    def test_gettysburg_source_derived_drm(self):
        s = clear_board()
        a = put(s, "CSA", "Chambersburg", 12, ("Lee", "Ewell", "A. P. Hill", "Longstreet"),
                army="Army of Northern Virginia", commander="Lee")
        put(s, "USA", "Gettysburg", 13, ("Meade", "Hancock", "Reynolds"),
            cavalry=("Pleasonton",), army="Army of the Potomac", commander="Meade", elite=1)
        s.validate()
        p = prepare_land_battle(s, a, "Chambersburg", "Gettysburg", supply_context(s, intercepted=True, defender_elite=1))
        self.assertEqual(p.inputs.attacker_drm, 4)
        self.assertEqual(p.inputs.defender_drm, 8)
        self.assertEqual(p.inputs.size, "large")
        self.assertEqual(p.drm["CSA"]["parts"]["commander"], 1)
        self.assertEqual(p.drm["USA"]["parts"]["subordinates"], 3)
        #Official33: CSA4+4=>8 gives4*, USA2+8=>10 gives6.
        from src.combat import resolve_roll
        r = resolve_roll(p.inputs, 4, 2)
        self.assertEqual((r["raw_crt_against_attacker"], r["raw_crt_against_defender"]), (6, 4))
        self.assertEqual(r["battle_winner"], "defender")

    def test_nashville_actual_army_vs_corps_resolution(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 6, ("Grant", "Sherman", "Thomas"),
                army="Army of the Potomac", commander="Grant", elite=1)
        put(s, "CSA", "Nashville", 4, ("J. Johnston",), commander="J. Johnston")
        s.dice_rng_state = random.Random(roll_seed(1, 1, 4, 4)).getstate()
        def retreat(work, side, battle_space, origin):
            c = RetreatCandidate("Murfreesboro", "reviewed-Nashville-Murfreesboro", "land", 1, side, True, False)
            return RetreatChoices(side, battle_space, origin, work.canonical_hash(), (c,))
        result = resolve_land_battle(s, a, "Clarksville, TN", "Nashville", supply_context(s, intercepted=True, retreat_provider=retreat))
        self.assertEqual(result["location"], "Nashville")
        self.assertFalse(result["continue_allowed"])
        self.assertEqual(s.spaces["Nashville"].infantry["USA"], 5)
        self.assertEqual(s.spaces["Murfreesboro"].infantry["CSA"], 1)
        self.assertEqual(s.sw, {"USA": {"value": 100, "direction": "-"}, "CSA": {"value": 100, "direction": "+"}})
        self.assertEqual(s.spaces["Nashville"].control, "CSA")
        self.assertEqual(s.armies["Army of the Potomac"]["elite"], 1)
        self.assertEqual(len(result["details"]["rolls"]), 3)
        s.validate()

    def test_a_failed_attack_from_a_friendly_stack_ends_the_move_mark(self):
        # A Corps mid-move through a friendly stack on Confederate ground
        # attacks and loses. It retreats into that stack, which shares the
        # 7.61 loss: the move is over, so the whole stack is checked (5.34).
        s = clear_board()
        put(s, "USA", "Clarksville, TN", 2, ("Sherman", "Thomas", "Hancock"))
        put(s, "USA", "Clarksville, TN", 4, ("Grant",))
        s.spaces["Clarksville, TN"].pc = "CSA"
        a = {"kind": "CORPS", "side": "USA", "space": "Clarksville, TN", "infantry": 4, "generals": ("Grant",),
             "cavalry": (), "army": None, "commander": "Grant", "elite": 0}
        put(s, "CSA", "Nashville", 8, ("J. Johnston",), commander="J. Johnston")
        s.__dict__["_in_transit"] = {"space": "Clarksville, TN", "generals": ("Grant",), "sp": 4, "army": None}
        s.validate()
        s.dice_rng_state = random.Random(roll_seed(3, 3)).getstate()
        r = resolve_land_battle(s, a, "Clarksville, TN", "Nashville", supply_context(s, retreat_provider=self.retreat_one("Clarksville, TN")))
        self.assertEqual(r["details"]["outcome"]["battle_winner"], "defender")
        self.assertEqual(r["details"]["retreats"]["USA"]["additional_loss"], 1)
        self.assertFalse(r["continue_allowed"])
        self.assertNotIn("_in_transit", s.__dict__)
        # The retreating Corps itself takes the 7.61 loss: 4 - 2 (CRT) - 1.
        self.assertEqual(r["surviving_formation"]["infantry"], 1)
        self.assertEqual(s.spaces["Clarksville, TN"].infantry["USA"], 3)
        s.validate()

    def test_a_defender_retreating_into_default_enemy_ground_loses_one_more(self):
        # 7.61 and the glossary: a space that began the game under enemy
        # control counts as holding an enemy PC, marker or not. A Union
        # defender driven out of Murfreesboro into Franklin (no marker,
        # Confederate by default) loses one more SP: 4 - 2 (CRT) - 1.
        s = clear_board()
        d = put(s, "USA", "Murfreesboro", 4, ("Sherman",))
        a = put(s, "CSA", "Nashville", 6, ("Bragg",))
        s.spaces["Nashville"].pc = None
        s.current_side = "CSA"
        self.assertIsNone(s.spaces["Franklin, TN"].pc)
        self.assertEqual(s.spaces["Franklin, TN"].control, "CSA")
        s.validate()
        s.dice_rng_state = random.Random(roll_seed(6, 1)).getstate()
        r = resolve_land_battle(s, a, "Nashville", "Murfreesboro",
                                supply_context(s, retreat_provider=self.retreat_one("Franklin, TN")))
        ret = r["details"]["retreats"]["USA"]
        self.assertEqual(ret["destination"], "Franklin, TN")
        self.assertEqual(ret["additional_loss"], 1)
        self.assertEqual(s.spaces["Franklin, TN"].infantry["USA"], 1)
        s.validate()

    def test_a_defender_retreating_into_neutral_ground_loses_nothing_more(self):
        # The nearby case: a Border State space with no marker is neutral.
        s = clear_board()
        put(s, "USA", "Bowling Green", 4, ("Sherman",))
        a = put(s, "CSA", "Nashville", 6, ("Bragg",))
        s.spaces["Nashville"].pc = None
        s.current_side = "CSA"
        dest = "Lebanon"
        s.spaces[dest].pc = None
        self.assertIsNone(s.spaces[dest].control)
        s.validate()
        s.dice_rng_state = random.Random(roll_seed(6, 1)).getstate()
        r = resolve_land_battle(s, a, "Nashville", "Bowling Green",
                                supply_context(s, retreat_provider=self.retreat_one(dest)))
        self.assertEqual(r["details"]["retreats"]["USA"]["additional_loss"], 0)
        self.assertEqual(s.spaces[dest].infantry["USA"], 2)

    def test_a_cavalry_force_takes_its_own_retreat_loss(self):
        # A Brigade alone retreating onto an enemy PC into a friendly stack loses
        # its own SP to 7.61, not one of the stack's infantry.
        s = clear_board()
        put(s, "USA", "Clarksville, TN", 2, ("Sherman", "Thomas"))
        put(s, "USA", "Clarksville, TN", 0, cavalry=("Pleasonton",))
        s.spaces["Clarksville, TN"].pc = "CSA"
        a = {"kind": "CAVALRY", "side": "USA", "space": "Clarksville, TN", "infantry": 0, "generals": ("Pleasonton",),
             "cavalry": ("Pleasonton",), "army": None, "commander": "Pleasonton", "elite": 0}
        put(s, "CSA", "Nashville", 1, ("J. Johnston",), commander="J. Johnston")
        s.dice_rng_state = random.Random(roll_seed(3, 1)).getstate()
        r = resolve_land_battle(s, a, "Clarksville, TN", "Nashville", supply_context(s, retreat_provider=self.retreat_one("Clarksville, TN")))
        self.assertEqual(r["details"]["retreats"]["USA"]["additional_loss"], 1)
        self.assertEqual(s.spaces["Clarksville, TN"].infantry["USA"], 2)
        self.assertNotIn("Pleasonton", s.cavalry)
        s.validate()

    def test_the_move_mark_follows_the_casualties_before_the_retreat_menu(self):
        # A retreat menu (the naval one validates the state) is read after the
        # casualties: the mid-move mark must already hold the mover's survivors.
        from src.simulation.responses import RetreatCandidate, RetreatChoices
        s = clear_board()
        put(s, "USA", "Clarksville, TN", 2, ("Sherman", "Thomas", "Hancock"))
        put(s, "USA", "Clarksville, TN", 6, ("Grant",))
        a = {"kind": "CORPS", "side": "USA", "space": "Clarksville, TN", "infantry": 6, "generals": ("Grant",),
             "cavalry": (), "army": None, "commander": "Grant", "elite": 0}
        put(s, "CSA", "Nashville", 4, ("J. Johnston",), commander="J. Johnston")
        s.__dict__["_in_transit"] = {"space": "Clarksville, TN", "generals": ("Grant",), "sp": 6, "army": None}
        s.dice_rng_state = random.Random(roll_seed(3, 1)).getstate()
        def menu(work, side, battle_space, origin):
            work.validate()
            c = RetreatCandidate("Murfreesboro", "test-edge", "land", 1, side, True, False)
            return RetreatChoices(side, battle_space, origin, work.canonical_hash(), (c,))
        r = resolve_land_battle(s, a, "Clarksville, TN", "Nashville", supply_context(s, retreat_provider=menu))
        self.assertEqual(r["details"]["outcome"]["battle_winner"], "attacker")
        self.assertEqual(r["details"]["casualties"]["USA"]["infantry_losses"], 1)
        s.validate()

    def test_source_little_rock_fort_protects_tied_result(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 2, ("Sherman",), commander="Sherman")
        put(s, "CSA", "Little Rock", 1)
        #Fixture actual printed example has fort +2; use defender die1+2=>3.
        s.spaces["Richmond"].fort = None
        s.spaces["Little Rock"].fort = "CSA"
        s.dice_rng_state = random.Random(roll_seed(4, 1)).getstate()
        r = resolve_land_battle(s, a, "Clarksville, TN", "Little Rock", supply_context(s))
        self.assertEqual(r["details"]["outcome"]["battle_winner"], "defender")
        self.assertFalse(r["details"]["outcome"]["asterisk_effective"])
        self.assertEqual(s.spaces["Clarksville, TN"].infantry["USA"], 1)
        self.assertEqual(s.spaces["Little Rock"].infantry["CSA"], 0)
        self.assertEqual(s.spaces["Little Rock"].fort, "CSA")

    def test_unknown_supply_preserves_everything_including_rng(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 2)
        put(s, "CSA", "Nashville", 1)
        before = s.to_dict()
        with self.assertRaises(RulesBlocked):
            resolve_land_battle(s, a, "Clarksville, TN", "Nashville", {"loc": lambda *args, **kwargs: None})
        self.assertEqual(s.to_dict(), before)

    def test_unknown_retreat_rolls_back_actual_dice_and_casualties(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 6, ("Grant", "Sherman", "Thomas"),
                army="Army of the Potomac", commander="Grant", elite=1)
        put(s, "CSA", "Nashville", 4, ("J. Johnston",), commander="J. Johnston")
        s.dice_rng_state = random.Random(roll_seed(1, 1, 4, 4)).getstate()
        before = s.to_dict()
        with self.assertRaises(RulesBlocked):
            resolve_land_battle(s, a, "Clarksville, TN", "Nashville", supply_context(s, intercepted=True))
        self.assertEqual(s.to_dict(), before)

    def test_defender_loc_cannot_use_attack_approach(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 2)
        put(s, "CSA", "Nashville", 1)
        def loc(*args, **kwargs):
            return {"status": "supplied", "path": ("Nashville", "Clarksville, TN", "Richmond")}
        with self.assertRaises(RulesBlocked):
            prepare_land_battle(s, a, "Clarksville, TN", "Nashville", {"loc": loc})

    def test_cavalry_intelligence_only_army_vs_army(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 6, ("Grant", "Sherman"), army="Army of the Potomac", commander="Grant")
        put(s, "CSA", "Nashville", 4, ("J. Johnston",), commander="J. Johnston")
        p = prepare_land_battle(s, a, "Clarksville, TN", "Nashville", supply_context(s))
        self.assertEqual(p.drm["USA"]["parts"]["commander"], 3)
        s.armies["Army of Northern Virginia"] = {"side":"CSA","space":"Nashville","commander":"J. Johnston","subordinates":[],"cavalry":[],"elite":0}
        s.spaces["Nashville"].army = "Army of Northern Virginia"
        p = prepare_land_battle(s, a, "Clarksville, TN", "Nashville", supply_context(s))
        self.assertEqual(p.drm["USA"]["parts"]["commander"], 1)
        self.assertEqual(p.drm["CSA"]["parts"]["commander"], 0)

    def test_union_inferior_army_only_one_subordinate(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 6, ("McDowell", "Sherman", "Thomas"), army="Army of the Potomac", commander="McDowell")
        put(s, "CSA", "Nashville", 6, ("Lee", "Longstreet"), cavalry=("Stuart",), army="Army of Northern Virginia", commander="Lee")
        p = prepare_land_battle(s, a, "Clarksville, TN", "Nashville", supply_context(s))
        self.assertEqual(p.drm["USA"]["parts"]["commander"], 0)
        self.assertEqual(p.drm["USA"]["subordinates"], ["Sherman"])
        self.assertEqual(len(p.drm["CSA"]["subordinates"]), 2)

    def test_force_ratio_exact_boundaries(self):
        for a_sp, d_sp, drm in ((6, 2, 2), (4, 1, 3), (5, 1, 4), (5, 2, 0)):
            s = clear_board()
            a = put(s, "USA", "Clarksville, TN", a_sp, ("Grant",), commander="Grant")
            put(s, "CSA", "Nashville", d_sp)
            p = prepare_land_battle(s, a, "Clarksville, TN", "Nashville", supply_context(s))
            self.assertEqual(p.drm["USA"]["parts"]["ratio"], drm)

    def test_army_removal_actual_sw_and_general_return(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 1, ("Grant",), army="Army of the Potomac", commander="Grant")
        d = remove_destroyed_force(s, "USA", "Clarksville, TN", formation=a)
        self.assertEqual(s.sw["USA"], {"value":90,"direction":"-"})
        self.assertEqual(s.generals["Grant"]["status"], "returning")
        self.assertEqual(s.generals["Grant"]["return_turn"], 2)
        self.assertEqual(s.army_return_track[0]["name"], "Army of the Potomac")
        self.assertEqual(len(d["sw_transactions"]), 1)
        s.validate()

    def test_zero_army_removed_before_retreat_can_merge_with_support(self):
        s = clear_board()
        put(s, "CSA", "Nashville", 1, ("J. Johnston",), army="Army of Northern Virginia", commander="J. Johnston")
        apply_force_loss(s, "CSA", "Nashville", 1)
        self.assertNotIn("Army of Northern Virginia", s.armies)
        self.assertEqual(s.sw["CSA"], {"value":92,"direction":"-"})
        self.assertEqual(s.generals["J. Johnston"]["space"], None)
        s.validate()

    def test_extra_general_choice_required_and_atomic_at_adapter(self):
        s = clear_board()
        put(s, "CSA", "Nashville", 2, ("J. Johnston", "Beauregard", "Polk"), commander="J. Johnston")
        with self.assertRaises(RulesBlocked):
            apply_force_loss(s, "CSA", "Nashville", 1)
        #Low-level helper mutates a supplied clone; caller must transact it.

    def test_empty_coastal_fort_assault_keeps_real_losses(self):
        s = clear_board()
        a = put(s, "USA", "Fort Monroe", 2)
        s.dice_rng_state = random.Random(roll_seed(1, 6)).getstate()
        r = resolve_amphibious_battle(s, a, "Fort Monroe", "Fort Fisher", supply_context(s))
        self.assertEqual(r["location"], "Fort Fisher")
        self.assertEqual(s.spaces["Fort Fisher"].infantry["USA"], 1)
        self.assertEqual(s.spaces["Fort Fisher"].control, "CSA")
        self.assertFalse(r["continue_allowed"])
        self.assertEqual(r["details"]["drm"]["USA"]["parts"]["ratio"], 4)

    def test_amphibious_category_net_cap(self):
        s = clear_board()
        a = put(s, "USA", "Fort Monroe", 2, ("Grant",), commander="Grant")
        put(s, "CSA", "Fort Fisher", 1)
        s.amphibious = 1
        s.spaces["Fort Fisher"].naval_weapons = {"ironclad":"CSA","torpedo":"CSA","hunley":"CSA"}
        p = prepare_land_battle(s, a, "Fort Monroe", "Fort Fisher", supply_context(s, naval=True))
        self.assertEqual(p.drm["amphibious_category"], {"attacker":1,"defender":6,"net_capped":-3})
        self.assertEqual(p.inputs.attacker_drm, 3)
        self.assertEqual(p.inputs.defender_drm, 3)

    def test_failed_amphibious_assault_does_not_take_empty_mainland(self):
        s = clear_board()
        a = put(s, "USA", "Fort Monroe", 2)
        put(s, "CSA", "Morehead City", 1)
        s.dice_rng_state = random.Random(roll_seed(4, 2)).getstate()
        #1:1*? Here4=>1,2=>1, noasterisk =>CSAformalwinner, survivingUSA1.
        r = resolve_amphibious_battle(s, a, "Fort Monroe", "Morehead City", supply_context(s))
        self.assertEqual(r["location"], "Fort Monroe")
        self.assertEqual(s.spaces["Morehead City"].infantry["CSA"], 0)
        self.assertEqual(s.spaces["Morehead City"].infantry["USA"], 0)
        self.assertEqual(s.spaces["Fort Monroe"].infantry["USA"], 1)

    def test_empty_fort_one_sp_assault_can_fail(self):
        s = clear_board()
        a = put(s, "USA", "Fort Monroe", 1)
        s.dice_rng_state = random.Random(roll_seed(1, 6)).getstate()
        r = resolve_amphibious_battle(s, a, "Fort Monroe", "Fort Fisher", supply_context(s))
        self.assertIsNone(r["location"])
        self.assertEqual(s.spaces["Fort Fisher"].infantry["USA"], 0)
        self.assertEqual(s.spaces["Fort Fisher"].control, "CSA")

    def test_unknown_resource_identity_blocks_before_roll(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 2)
        put(s, "CSA", "Nashville", 1)
        s.spaces["Nashville"].resource_value = None
        before = s.to_dict()
        with self.assertRaises(RulesBlocked):
            resolve_land_battle(s, a, "Clarksville, TN", "Nashville", supply_context(s))
        self.assertEqual(s.to_dict(), before)

    def test_actual_cavalry_death_schedules_sp_and_general_separately(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 6, ("Grant", "Sherman", "Thomas"),
                army="Army of the Potomac", commander="Grant", elite=1)
        put(s, "CSA", "Nashville", 2, ("Lee",), cavalry=("Stuart",),
            army="Army of Northern Virginia", commander="Lee")
        s.dice_rng_state = random.Random(roll_seed(1, 5, 4, 1)).getstate()
        r = resolve_land_battle(s, a, "Clarksville, TN", "Nashville", supply_context(s))
        self.assertEqual(r["details"]["casualties"]["CSA"]["general_casualty"], "Stuart")
        self.assertEqual(s.generals["Stuart"]["status"], "returning")
        self.assertEqual(s.generals["Stuart"]["return_turn"], 4)
        self.assertEqual(s.cavalry_sp_return_track[0]["return_turn"], 2)
        self.assertEqual(s.cavalry_sp_return_track[0]["sp"], 1)
        self.assertNotIn("Stuart", s.cavalry)
        self.assertEqual(s.spaces["Nashville"].infantry["CSA"], 1)
        self.assertEqual(s.armies["Army of the Potomac"]["elite"], 0)
        s.validate()

    def test_cavalry_sp_loss_does_not_return_replacement_infantry(self):
        s = clear_board()
        put(s, "CSA", "Nashville", 0, cavalry=("Stuart",))
        apply_force_loss(s, "CSA", "Nashville", 1, cavalry_losses=("Stuart",))
        self.assertEqual(s.generals["Stuart"]["return_turn"], 4)
        self.assertEqual(s.cavalry_sp_return_track, [])
        self.assertNotIn("Stuart", s.cavalry)
        s.validate()

    def test_corp_commander_death_stops_winning_continuation(self):
        s = clear_board()
        a = put(s, "CSA", "Clarksville, TN", 4, ("Longstreet",), commander="Longstreet")
        put(s, "USA", "Bowling Green", 2)
        s.dice_rng_state = random.Random(roll_seed(6, 1, 1)).getstate()
        response = BattleResponseEffects("CSA", 28, extra_drm=2)
        r = resolve_land_battle(s, a, "Clarksville, TN", "Bowling Green", supply_context(s, responses=(response,)))
        self.assertEqual(r["details"]["winner"], "CSA")
        self.assertTrue(r["details"]["outcome"]["may_continue_before_other_checks"])
        self.assertFalse(r["continue_allowed"])
        self.assertEqual(s.generals["Longstreet"]["status"], "killed")
        self.assertIsNone(r["surviving_formation"]["commander"])
        self.assertEqual(r["surviving_formation"]["kind"], "DIVISION")

    def test_source_attacker_supply_requires_friendly_approach(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 2)
        put(s, "CSA", "Nashville", 1)
        s.spaces["Clarksville, TN"].pc = "CSA"
        p = prepare_land_battle(s, a, "Clarksville, TN", "Nashville", supply_context(s))
        self.assertFalse(p.supplied["USA"])
        self.assertEqual(p.drm["CSA"]["parts"]["opponent_out_of_supply"], 2)

    def test_battle_loc_queries_approach_for_attacker(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 2)
        put(s, "CSA", "Nashville", 1)
        calls = []
        def loc(work, side, space, **kwargs):
            calls.append((side, space, kwargs.get("excluded_space")))
            return True
        prepare_land_battle(s, a, "Clarksville, TN", "Nashville", {"loc":loc})
        self.assertEqual(calls, [("USA","Clarksville, TN",None),("CSA","Nashville","Clarksville, TN")])

    def test_coastal_oos_immunity_is_not_a_loc(self):
        s = clear_board()
        a = put(s, "USA", "Fort Monroe", 2)
        put(s, "CSA", "Fort Fisher", 1)
        p = prepare_land_battle(s, a, "Fort Monroe", "Fort Fisher", {
            "naval":True, "loc":lambda work, side, space, **kwargs: True if side=="USA" else None})
        self.assertEqual(p.drm["USA"]["parts"]["opponent_out_of_supply"], 0)
        self.assertEqual(p.supply_evidence["CSA"]["actual_loc"], "not inferred")

    def test_amphibious_target_fort_does_not_supply_attacking_force(self):
        s = clear_board()
        a = put(s, "USA", "Fort Monroe", 2)
        put(s, "CSA", "Fort Fisher", 1)
        p = prepare_land_battle(s, a, "Fort Monroe", "Fort Fisher", {
            "naval":True, "loc":lambda work, side, space, **kwargs: False})
        self.assertEqual(p.drm["CSA"]["parts"]["opponent_out_of_supply"], 2)
        self.assertEqual(p.drm["USA"]["parts"]["opponent_out_of_supply"], 0)

    def test_actual_second_in_command_protected_from_density_removal(self):
        s = clear_board()
        put(s, "USA", "Nashville", 2, ("Grant", "McClellan", "Sherman", "Thomas", "Hancock"),
            army="Army of the Potomac", commander="Grant")
        #After2->1SP there are5 generals; only4per5.29. McClellan is
        #actualhighest-Pnoncommander even absent a cachedsecondfield.
        with self.assertRaises(ValueError):
            apply_force_loss(s, "USA", "Nashville", 1, context={
                "choose_excess_generals":lambda view, side, eligible, count: ("McClellan",)})

    def test_inferior_general_can_be_selected_by_enemy_for_density(self):
        s = clear_board()
        put(s, "USA", "Nashville", 2, ("Grant", "McClellan", "Sherman", "Thomas", "Hancock"),
            army="Army of the Potomac", commander="Grant")
        seen = []
        def enemy_choice(view, side, eligible, count):
            seen.append((view["own_hand"], side, eligible, count))
            self.assertNotIn("McClellan", eligible)
            self.assertNotIn("Grant", eligible)
            return ("Sherman",)
        apply_force_loss(s, "USA", "Nashville", 1, context={"choose_excess_generals":enemy_choice})
        self.assertEqual(s.generals["Sherman"]["status"], "returning")
        self.assertEqual(s.generals["McClellan"]["space"], "Nashville")
        self.assertEqual(seen[0][1:], ("USA",("Sherman","Thomas","Hancock"),1))
        s.validate()

    def test_qualified_battle_sets_ep_only_while_real_card_held(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 6, ("Grant", "Sherman", "Thomas"), army="Army of the Potomac", commander="Grant", elite=1)
        put(s, "CSA", "Nashville", 4, ("J. Johnston",), commander="J. Johnston")
        s.deck.draw_pile.remove(81)
        s.hands["USA"].append(81)
        s.dice_rng_state = random.Random(roll_seed(1,1,4,4)).getstate()
        resolve_land_battle(s,a,"Clarksville, TN","Nashville",supply_context(s,intercepted=True,retreat_provider=self.retreat_one("Murfreesboro")))
        self.assertTrue(s.ep_qualified_while_held)
        self.assertIn(81,s.hands["USA"])

    def test_large_battle_army_elimination_before_sw_outcome(self):
        s = clear_board()
        a = put(s, "USA", "Clarksville, TN", 15, ("Grant", "Sherman", "Thomas"),
                army="Army of the Potomac", commander="Grant")
        put(s, "CSA", "Nashville", 5, ("Lee", "Longstreet"),
            army="Army of Northern Virginia", commander="Lee")
        s.dice_rng_state = random.Random(roll_seed(4,1,4)).getstate()
        r = resolve_land_battle(s,a,"Clarksville, TN","Nashville",supply_context(s))
        self.assertEqual(r["details"]["winner"],"USA")
        self.assertEqual(s.spaces["Nashville"].infantry["USA"],12)
        self.assertNotIn("Army of Northern Virginia",s.armies)
        self.assertEqual(s.sw["USA"],{"value":105,"direction":"+"})
        self.assertEqual(s.sw["CSA"],{"value":87,"direction":"-"})
        self.assertEqual([t["base"] for t in r["details"]["sw_transactions"]],[-5,3,-5])
        log = next(x for x in s.logs if x["kind"]=="battle")
        self.assertEqual(log["armies"]["CSA"],"Army of Northern Virginia")
        self.assertEqual(log["owning_normal_round"]["USA"],1)

    def test_destroyed_army_still_wins_and_pays_removal_before_gain(self):
        s=clear_board()
        a=put(s,"USA","Clarksville, TN",15,("Grant","Sherman","Thomas"),
              army="Army of the Potomac",commander="Grant")
        put(s,"CSA","Nashville",5,("Lee","Longstreet"),
            army="Army of Northern Virginia",commander="Lee")
        s.dice_rng_state=random.Random(roll_seed(4,6,4)).getstate()
        r=resolve_land_battle(s,a,"Clarksville, TN","Nashville",supply_context(s))
        self.assertEqual(r["details"]["winner"],"CSA")
        self.assertEqual(r["details"]["occupation"],"attacker")
        self.assertFalse(r["continue_allowed"])
        self.assertEqual(s.spaces["Nashville"].infantry["USA"],9)
        self.assertNotIn("Army of Northern Virginia",s.armies)
        self.assertEqual(s.sw["CSA"],{"value":97,"direction":"+"})
        self.assertEqual(s.sw["USA"],{"value":95,"direction":"-"})
        self.assertEqual([t["base"] for t in r["details"]["sw_transactions"]],[-5,3,-5])

    def test_high_force_ratio_exempts_attacker_general_casualty(self):
        s = clear_board()
        a = put(s,"USA","Clarksville, TN",6,("Grant",),commander="Grant")
        put(s,"CSA","Nashville",2)
        s.dice_rng_state = random.Random(roll_seed(5,6)).getstate()
        r=resolve_land_battle(s,a,"Clarksville, TN","Nashville",supply_context(s))
        self.assertEqual(r["details"]["outcome"]["attacker_modified"],10)
        self.assertEqual(len(r["details"]["rolls"]),1)
        self.assertEqual(s.generals["Grant"]["status"],"map")

    def test_enemy_controlled_approach_adds_attacker_retreat_loss_without_pc(self):
        s = clear_board()
        a=put(s,"USA","Clarksville, TN",2)
        put(s,"CSA","Nashville",1)
        s.spaces["Clarksville, TN"].pc=None
        s.dice_rng_state=random.Random(roll_seed(1,1)).getstate()
        r=resolve_land_battle(s,a,"Clarksville, TN","Nashville",supply_context(s))
        #OOSattacker: defending roll1+2=>3causes1; compulsoryretreatonto
        #enemy-controlled originalConfederateapproach costsremaining1.
        self.assertEqual(s.spaces["Clarksville, TN"].infantry["USA"],0)
        self.assertEqual(r["details"]["retreats"]["USA"]["additional_loss"],1)

    def test_card105_penalty_floors_the_commander_rating_at_zero(self):
        # Settled ruling: #105's -2 never takes a rating below zero (7.52's floor).
        s=clear_board()
        a=put(s,"USA","Clarksville, TN",3,("McDowell",),cavalry=("Pleasonton",),
              army="Army of the Potomac",commander="McDowell")
        put(s,"CSA","Nashville",2)
        effects=BattleResponseEffects("CSA",105,enemy_commander_penalty=2,
             exclude_enemy_cavalry_ratings=True,enemy_cavalry_casualty_immune=True)
        p=prepare_land_battle(s,a,"Clarksville, TN","Nashville",supply_context(s,responses=(effects,)))
        self.assertEqual(p.drm["USA"]["parts"]["commander"],0)

    def test_two_cavalry_brigades_defend_with_no_commander_rating(self):
        # 7.44: a Cavalry Brigade's rating applies only if its general is the
        # sole general in the space.
        from src.simulation.battle import defending_formation
        s=clear_board()
        a=put(s,"USA","Clarksville, TN",4,("Grant",))
        a.update(kind="CORPS",commander="Grant")
        put(s,"CSA","Nashville",1,cavalry=("Forrest","Wheeler"))
        d=defending_formation(s,"CSA","Nashville")
        self.assertEqual((d["kind"],d["commander"]),("CORPS",None))
        p=prepare_land_battle(s,a,"Clarksville, TN","Nashville",supply_context(s))
        self.assertEqual(p.drm["CSA"]["parts"]["commander"],0)

    def test_card105_normal_rating_subtraction_and_cavalry_exclusion(self):
        s=clear_board()
        a=put(s,"USA","Clarksville, TN",3,("Grant", "Sherman"),cavalry=("Pleasonton",),
              army="Army of the Potomac",commander="Grant")
        put(s,"CSA","Nashville",2)
        effects=BattleResponseEffects("CSA",105,enemy_commander_penalty=2,
             exclude_enemy_cavalry_ratings=True,enemy_cavalry_casualty_immune=True)
        p=prepare_land_battle(s,a,"Clarksville, TN","Nashville",supply_context(s,responses=(effects,)))
        self.assertEqual(p.drm["USA"]["parts"]["commander"],1)
        self.assertEqual(p.drm["USA"]["subordinates"],["Sherman"])

    def test_army_detachment_can_leave_supported_low_rank_general(self):
        s=clear_board()
        a=put(s,"USA","Clarksville, TN",6,("Grant","Sherman","Thomas","Hancock"),
              army="Army of the Potomac",commander="Grant")
        put(s,"CSA","Nashville",2)
        a["generals"]=("Grant","Sherman","Thomas")
        a["infantry"]=5
        p=prepare_land_battle(s,a,"Clarksville, TN","Nashville",supply_context(s))
        self.assertEqual(p.attacker["infantry"],5)
        a["generals"]=("Grant","Thomas","Hancock")
        with self.assertRaises(RulesBlocked):
            prepare_land_battle(s,a,"Clarksville, TN","Nashville",supply_context(s))

    def test_battle_detached_corps_updates_source_army_roster(self):
        s=clear_board()
        put(s,"USA","Washington, DC",5,("McDowell","Burnside","Sherman"),
            army="Army of the Potomac",commander="McDowell",cavalry=("Pleasonton",))
        moving={"kind":"CORPS","side":"USA","infantry":2,"generals":("Sherman",),
                "cavalry":(),"army":None,"commander":"Sherman","elite":0}
        s.dice_rng_state=random.Random(roll_seed(1,6)).getstate()
        result=resolve_amphibious_battle(s,moving,"Washington, DC","Fort Fisher",supply_context(s))
        self.assertEqual(result["location"],"Fort Fisher")
        self.assertEqual(s.generals["Sherman"]["space"],"Fort Fisher")
        self.assertNotIn("Sherman",s.armies["Army of the Potomac"]["subordinates"])
        self.assertEqual(s.armies["Army of the Potomac"]["commander"],"McDowell")
        self.assertEqual(s.armies["Army of the Potomac"]["cavalry"],["Pleasonton"])
        self.assertEqual(s.spaces["Washington, DC"].infantry["USA"],3)
        s.validate()

    def test_actual_naval_retreat_after_land_battle_uses_whole_surviving_force(self):
        from src.simulation.naval_retreat import naval_retreat_choices,execute_naval_retreat
        from src.simulation.naval import NavalResolver
        from src.simulation.supply import SupplyResolver
        s=clear_board()
        #A constructed actual open-river position. Removedfortcountersremain
        #available; no militarybonus or assumedUNC flag is introduced.
        for name in ("Dover, TN","Columbus, KY","Richmond"):
            if s.spaces[name].fort=="CSA":
                s.spaces[name].fort=None
                s.available_forts["CSA"]+=1
        attacking=put(s,"CSA","Murfreesboro",4,("J. Johnston",),commander="J. Johnston")
        put(s,"USA","Nashville",3,("Burnside",),commander="Burnside")
        s.dice_rng_state=random.Random(roll_seed(5,1)).getstate()
        graph=MapGraph.load()
        def loc(work,side,name,excluded_space=None):
            return SupplyResolver(work,graph,NavalResolver(work,graph)).loc(side,name,excluded_space=excluded_space)
        def choices(work,side,space,approach):
            return naval_retreat_choices(work,graph,side,space,approach,loc)
        def execute(work,force,space,approach,selected):
            return execute_naval_retreat(work,graph,force,space,approach,selected,loc)
        result=resolve_land_battle(s,attacking,"Murfreesboro","Nashville",{
            "loc":loc,"retreat_provider":choices,
            "choose_retreat":lambda view,menu:next(c for c in menu.highest_priority() if c.destination=="Alton"),
            "naval_retreat_executor":execute})
        retreat=result["details"]["retreats"]["USA"]
        self.assertEqual(retreat["destination"],"Alton")
        self.assertEqual(retreat["naval_execution"]["card_payments"],0)
        self.assertEqual(retreat["naval_execution"]["normal_plays_added"],0)
        self.assertEqual(s.generals["Burnside"]["space"],"Alton")
        self.assertEqual(s.spaces["Alton"].infantry["USA"],1)
        self.assertEqual(s.spaces["Nashville"].infantry["CSA"],3)
        self.assertEqual(s.spaces["Nashville"].control,"USA")
        self.assertEqual(s.deck.discard,[])
        s.validate()


if __name__ == "__main__":
    unittest.main()
