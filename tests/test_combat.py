"""Hand-worked rules examples and deliberately diagnostic boundaries.

Run from project root: python3 -m unittest discover -s tests -p test_combat.py -v
These checks do not validate legal routes, final DRM derivation or full games.
"""
import unittest

from src.combat import Battle, UnsupportedEncounter, forecast, raw_winner_tables, resolve_roll


class CombatExamples(unittest.TestCase):
    def test_p34_example_one_ordinary_space(self):
        # Printed example:3 Union vs6 CSA; final2/3; dice6/4 =>8/7 =>2*/2.
        result = resolve_roll(Battle(3, 6, 2, 3), 6, 4)
        self.assertEqual(result["battle_winner"], "attacker")
        self.assertEqual(result["occupation"], "attacker")
        self.assertEqual((result["attacker_sp_before_retreat"], result["defender_sp_before_retreat"]), (1, 4))

    def test_p34_example_two_resource_cancels_star(self):
        # Sherman2SP vs1SP Little Rock resource; final4/0 dice3/3 =>7/3.
        result = resolve_roll(Battle(2, 1, 4, 0, resource_or_capital=True, defender_fort=True), 3, 3)
        self.assertFalse(result["asterisk_effective"])
        self.assertEqual(result["battle_winner"], "defender")
        self.assertEqual(result["occupation"], "defender")
        self.assertEqual((result["attacker_sp_before_retreat"], result["defender_sp_before_retreat"]), (1, 0))

    def test_two_to_one_is_not_a_win_probability(self):
        self.assertEqual(forecast(Battle(6, 3, 0, 0), include_rolls=False)["battle_win_pairs"], 6)
        self.assertEqual(forecast(Battle(6, 3, 4, 0), include_rolls=False)["battle_win_pairs"], 30)
        self.assertEqual(forecast(Battle(6, 3, 0, 4), include_rolls=False)["battle_win_pairs"], 2)

    def test_resource_can_be_captured_despite_low_raw_win_chance(self):
        # Every attack roll kills the1SP defender. The2SP attacker survives
        # every defender roll. Losing tied CRT still takes unfortified land
        # under7.33, while the battle winner remains the defender30times.
        f = forecast(Battle(2, 1, 3, 0, resource_or_capital=True), include_rolls=False)
        self.assertEqual(f["battle_win_pairs"], 6)
        self.assertEqual(f["capture_pairs"], 36)
        self.assertEqual(f["attacker_alive_pairs"], 36)

    def test_land_fort_inference_is_explicit_and_sensitivity_available(self):
        default = resolve_roll(Battle(1, 1, 3, 0, defender_fort=True), 4, 4)
        alternate = resolve_roll(Battle(1, 1, 3, 0, defender_fort=True,
                                      land_fort_mutual_elimination_profile="mutual_rescue"), 4, 4)
        self.assertEqual(default["occupation"], "defender")
        self.assertFalse(default["mutual_elimination_rescue"])
        self.assertEqual(alternate["occupation"], "attacker")
        self.assertTrue(alternate["mutual_elimination_rescue"])

    def test_damage_cap_can_leave_raw_winner_dead_and_defender_in_place(self):
        # Medium1:6,A modified10 inflicts3CRT capped at2SP; Droll1
        # inflicts1. A wins3vs1CRT but dies; surviving4defenders remain.
        r = resolve_roll(Battle(1, 6, 9, 0), 1, 1)
        self.assertEqual(r["battle_winner"], "attacker")
        self.assertEqual((r["attacker_sp_before_retreat"], r["defender_sp_before_retreat"]), (0, 4))
        self.assertEqual(r["occupation"], "defender")

    def test_section18_one_one_star_one_sp_cannot_take_fort(self):
        # Asterisk wins printed battle, but a surviving zero-SP fort remains.
        for d_sp in (0, 1):
            result = resolve_roll(Battle(1, d_sp, 4, 0, defender_fort=True, naval=True), 3, 4)
            self.assertEqual(result["battle_winner"], "attacker")
            self.assertEqual(result["occupation"], "defender")
            self.assertEqual(result["attacker_sp_before_retreat"], 0)
            self.assertFalse(result["mutual_elimination_rescue"])

    def test_section18_one_one_no_star_ungarrisoned_fort(self):
        one = resolve_roll(Battle(1, 0, 0, 0, defender_fort=True, naval=True), 4, 4)
        two = resolve_roll(Battle(2, 0, 0, 0, defender_fort=True, naval=True), 4, 4)
        self.assertEqual((one["battle_winner"], one["occupation"]), ("defender", "defender"))
        self.assertEqual((two["battle_winner"], two["occupation"]), ("attacker", "attacker"))

    def test_section18_two_sp_ungarrisoned_fort_always_capture(self):
        # +4 force ratio is unavoidable; maximal defender final DRM3.
        # A force of2+ survives max1fort loss; it wins all36 die pairs.
        for a_sp in (2, 3):
            for d_drm in range(4):
                f = forecast(Battle(a_sp, 0, 4, d_drm, defender_fort=True, naval=True), include_rolls=False)
                self.assertEqual(f["capture_pairs"], 36)

    def test_section18_zero_zero_ungarrisoned_fort(self):
        result = resolve_roll(Battle(1, 0, 0, 0, defender_fort=True, naval=True), 1, 1)
        self.assertEqual(result["battle_winner"], "attacker")
        self.assertEqual(result["occupation"], "attacker")

    def test_mutual_elimination_no_star_keeps_both_one(self):
        result = resolve_roll(Battle(1, 1, 0, 0), 4, 4)
        self.assertEqual(result["battle_winner"], "defender")
        self.assertEqual((result["attacker_sp_before_retreat"], result["defender_sp_before_retreat"]), (1, 1))
        self.assertTrue(result["mutual_elimination_rescue"])

    def test_mutual_elimination_star_keeps_only_winner_one(self):
        result = resolve_roll(Battle(1, 1, 3, 0), 4, 4)
        self.assertEqual(result["battle_winner"], "attacker")
        self.assertEqual((result["attacker_sp_before_retreat"], result["defender_sp_before_retreat"]), (1, 0))
        self.assertEqual(result["occupation"], "attacker")

    def test_mutual_elimination_protected_cancels_star(self):
        result = resolve_roll(Battle(1, 1, 3, 0, resource_or_capital=True), 4, 4)
        self.assertEqual(result["battle_winner"], "defender")
        self.assertEqual((result["attacker_sp_before_retreat"], result["defender_sp_before_retreat"]), (1, 1))

    def test_raw_result_not_capped_losses_decides_winner(self):
        # Medium3:3; A modified10 gives3*; D10 gives3. Both die; A gets1.
        result = resolve_roll(Battle(3, 3, 9, 9), 1, 1)
        self.assertEqual(result["battle_winner"], "attacker")
        self.assertEqual((result["attacker_sp_before_retreat"], result["defender_sp_before_retreat"]), (1, 0))
        # Medium6:1; A10 causes3* (only1taken), D10 causes3; still tiedCRT.
        result = resolve_roll(Battle(6, 1, 9, 9, resource_or_capital=True), 1, 1)
        self.assertEqual(result["battle_winner"], "defender")
        self.assertEqual((result["attacker_sp_before_retreat"], result["defender_sp_before_retreat"]), (4, 0))
        self.assertEqual(result["occupation"], "attacker")

    def test_defender_dies_land_and_naval_diverge(self):
        # Small3:1, A4 D4=>1/1 (defender wins); defender is eliminated.
        land = resolve_roll(Battle(3, 1, 0, 0), 4, 4)
        naval = resolve_roll(Battle(3, 1, 0, 0, naval=True), 4, 4)
        self.assertEqual(land["battle_winner"], "defender")
        self.assertEqual(naval["battle_winner"], "defender")
        self.assertEqual(land["occupation"], "attacker")
        self.assertEqual(naval["occupation"], "none")
        self.assertTrue(land["may_continue_before_other_checks"])
        self.assertFalse(naval["may_continue_before_other_checks"])

    def test_defender_general_stops_empty_space_continuation(self):
        result = resolve_roll(Battle(3, 1, 0, 0, defender_general=True), 4, 4)
        self.assertEqual(result["occupation"], "attacker")
        self.assertFalse(result["may_continue_before_other_checks"])

    def test_exactly_two_to_one_not_enough_for_losing_empty_defender_case(self):
        result = resolve_roll(Battle(2, 1, 0, 0, resource_or_capital=True), 4, 4)
        self.assertEqual(result["battle_winner"], "defender")
        self.assertEqual(result["occupation"], "attacker")
        self.assertFalse(result["may_continue_before_other_checks"])

    def test_division_or_cavalry_cannot_continue_after_battle(self):
        for kind in ("division", "cavalry"):
            r = resolve_roll(Battle(3, 1, 0, 0, attacker_force=kind), 4, 4)
            self.assertFalse(r["may_continue_before_other_checks"])

    def test_size_boundaries(self):
        self.assertEqual(Battle(3, 2, 0, 0).size, "small")
        self.assertEqual(Battle(3, 3, 0, 0).size, "medium")
        self.assertEqual(Battle(10, 9, 0, 0).size, "medium")
        self.assertEqual(Battle(10, 10, 0, 0).size, "large")

    def test_high_drm_saturates_row_ten(self):
        self.assertEqual(forecast(Battle(12, 12, 9, 9))["capture_pairs"],
                         forecast(Battle(12, 12, 20, 20))["capture_pairs"])

    def test_non_crt_encounters_rejected(self):
        for kwargs in (
            dict(attacker_sp=10, defender_sp=1),
            dict(attacker_sp=1, defender_sp=10),
            dict(attacker_sp=1, defender_sp=0),
            dict(attacker_sp=1, defender_sp=0, defender_fort=True),
        ):
            with self.assertRaises(UnsupportedEncounter):
                Battle(attacker_drm=0, defender_drm=0, **kwargs)

    def test_invalid_inputs_rejected(self):
        for args in ((0, 1, 0, 0), (1, -1, 0, 0), (1, 1, -1, 0), (True, 1, 0, 0), (1.0, 1, 0, 0)):
            with self.assertRaises(ValueError):
                Battle(*args)
        for dice in ((0, 1), (1, 7), (True, 1), (1.0, 1)):
            with self.assertRaises(ValueError):
                resolve_roll(Battle(1, 1, 0, 0), *dice)

    def test_all_rolls_accounted_for_and_survivors_bounded(self):
        for a_sp in range(1, 16):
            for d_sp in range(1, 16):
                if a_sp >= 10 * d_sp or d_sp >= 10 * a_sp:
                    continue
                for a_drm, d_drm in ((0, 0), (4, 0), (0, 4), (9, 9)):
                    for protected in (False, True):
                        f = forecast(Battle(a_sp, d_sp, a_drm, d_drm, resource_or_capital=protected))
                        self.assertEqual(len(f["rolls"]), 36)
                        self.assertGreaterEqual(f["capture_pairs"], 0)
                        self.assertLessEqual(f["capture_pairs"], 36)
                        for r in f["rolls"]:
                            self.assertTrue(0 <= r["attacker_sp_before_retreat"] <= a_sp)
                            self.assertTrue(0 <= r["defender_sp_before_retreat"] <= d_sp)
                            if r["occupation"] == "attacker":
                                self.assertGreater(r["attacker_sp_before_retreat"], 0)

    def test_printed_tables_are_monotone_and_protection_never_helps_attacker(self):
        tables = raw_winner_tables()["tables"]
        for size in ("small", "medium", "large"):
            ordinary = tables[size + "_other_space"]
            protected = tables[size + "_resource_capital"]
            for table in (ordinary, protected):
                for a in range(10):
                    for d in range(10):
                        self.assertTrue(0 <= table[a][d] <= 36)
                        if a < 9:
                            self.assertLessEqual(table[a][d], table[a+1][d])
                        if d < 9:
                            self.assertGreaterEqual(table[a][d], table[a][d+1])
            for a in range(10):
                for d in range(10):
                    self.assertLessEqual(protected[a][d], ordinary[a][d])


if __name__ == "__main__":
    unittest.main()
