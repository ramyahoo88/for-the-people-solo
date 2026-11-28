"""Defense cells are an external audit fixture, not implementation-derived expectations."""
from pathlib import Path
import json
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build_battle_aid import defense_maxima
from src.combat import Battle,forecast

class DefenseAid(unittest.TestCase):
    def test_all_180_cells_match_the_supplied_audit_reference(self):
        tables=json.loads((ROOT/'evidence/combat_tables.json').read_text())['tables']
        expected=json.loads((ROOT/'tests/fixtures/defense_tables_audit.json').read_text())['tables']
        self.assertEqual(defense_maxima(tables),expected)

    def test_below_floor_protected_case_cannot_use_raw_wins_as_a_defense_test(self):
        result=forecast(Battle(2,1,3,0,resource_or_capital=True),include_rolls=False)
        self.assertEqual(result['battle_win_pairs'],6)
        self.assertEqual(result['capture_pairs'],36)

    def test_defender_floor_checks_do_not_require_the_attacker_floor(self):
        for a,d,ad,dd in [(1,4,6,0),(1,6,9,0),(2,6,9,2),(3,17,9,9)]:
            for protected in (False,True):
                result=forecast(Battle(a,d,ad,dd,resource_or_capital=protected,defender_fort=True),include_rolls=False)
                self.assertLessEqual(result['capture_pairs'],result['battle_win_pairs'])
