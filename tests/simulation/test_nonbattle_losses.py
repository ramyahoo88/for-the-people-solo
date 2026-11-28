"""Nonbattle losses must not require an unused combat commander choice."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from src.simulation.battle import apply_force_loss, defending_formation
from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.phase_actions import resolve_attrition_with_choices
from src.simulation.state import RulesBlocked, WorldState
from src.simulation.supply import SupplyResolver


ROOT=Path(__file__).resolve().parents[2]
ACTUAL036=ROOT/"evidence/pass13/operator_pilot/private_after_036.json"
ACTUAL036_HASH="e13f4cfd0d9749b296851ccde42985cf1a61501bbc82eccdf4f68bc0590548c9"


class NonbattleLossTests(unittest.TestCase):
    def setUp(self):
        self.state=WorldState.from_dict(json.loads(ACTUAL036.read_text()))
        self.assertEqual(self.state.canonical_hash(),ACTUAL036_HASH)

    def test_actual_tied_Grafton_loss_changes_only_one_infantry(self):
        s=self.state
        self.assertEqual(s.spaces['Grafton'].generals,['Burnside','Buell'])
        self.assertEqual(s.generals['Burnside']['political'],s.generals['Buell']['political'])
        expected=deepcopy(s.to_dict());expected['spaces']['Grafton']['infantry']['USA']-=1
        result=apply_force_loss(s,'USA','Grafton',1,cause='normal attrition9.1')
        self.assertEqual(result,{'side':'USA','space':'Grafton','infantry_losses':1,
                                 'cavalry_losses':[],'cause':'normal attrition9.1','sw_transactions':[]})
        self.assertEqual(s.to_dict(),expected)
        s.validate()

    def test_actual_full_attrition_uses_positive_LOC_and_physical_losses(self):
        s=self.state;graph=MapGraph.load();queries=[]
        def loc(work,side,name):
            result=SupplyResolver(work,graph,NavalResolver(work,graph)).loc(side,name)
            self.assertEqual(result.status,'supplied',(side,name,result.to_dict()))
            queries.append((side,name))
            return result
        expected=deepcopy(s.to_dict())
        expected_losses={('USA','Grafton'),('USA','Winchester, VA'),('USA','Washington, DC'),
                         ('USA','Urbana'),('USA','Zanesville'),('CSA','Charleston, WV')}
        for side,name in expected_losses:expected['spaces'][name]['infantry'][side]-=1
        before_totals={side:s.total_infantry(side) for side in ('USA','CSA')}
        receipt=resolve_attrition_with_choices(s,loc)
        actual={(r['side'],r['space']):r for r in receipt.details['losses']}
        self.assertEqual(set(actual),expected_losses)
        self.assertTrue(all(r['normal_loss']==1 and r['forage_loss']==0 for r in actual.values()))
        self.assertTrue(queries)
        self.assertIn(('USA','Grafton'),queries)
        self.assertEqual(s.to_dict(),expected)
        self.assertEqual(s.total_infantry('USA'),before_totals['USA']-5)
        self.assertEqual(s.total_infantry('CSA'),before_totals['CSA']-1)
        s.validate()

    def test_actual_combat_commander_tie_still_needs_owning_choice(self):
        s=self.state;before=s.canonical_hash()
        with self.assertRaises(RulesBlocked) as caught:
            defending_formation(s,'USA','Grafton')
        self.assertEqual(caught.exception.subsystem,'battle_commander')
        self.assertEqual(set(caught.exception.details['choices']),{'Burnside','Buell'})
        chosen=defending_formation(s,'USA','Grafton',commander='Buell')
        self.assertEqual(chosen['commander'],'Buell')
        self.assertEqual(s.canonical_hash(),before)

    def test_actual_overloss_rejected_before_any_mutation(self):
        s=self.state;before=s.canonical_hash()
        self.assertEqual(s.spaces['Grafton'].infantry['USA'],5)
        with self.assertRaisesRegex(ValueError,'Cannot lose more actual SP'):
            apply_force_loss(s,'USA','Grafton',6,cause='invalid test request')
        self.assertEqual(s.canonical_hash(),before)


if __name__=='__main__':unittest.main()
