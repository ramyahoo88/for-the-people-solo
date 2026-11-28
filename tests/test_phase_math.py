"""Published numeric examples and independent ordinary-phase boundary cases."""
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from phase_math import *

class AttritionExamples(unittest.TestCase):
    def test_printed_foraging_three_sp_example(self):
        r=compute_attrition(3,False)
        self.assertEqual((r.normal_loss,r.after_normal,r.forage_loss,r.final_sp),(1,2,0,2))
    def test_printed_foraging_seven_sp_example(self):
        r=compute_attrition(7,False)
        self.assertEqual((r.normal_loss,r.after_normal,r.forage_loss,r.final_sp),(2,5,1,4))
    def test_normal_size_boundaries(self):
        expected={0:0,1:1,2:2,3:2,6:5,7:5,15:13}
        for start,end in expected.items():self.assertEqual(compute_attrition(start,True).final_sp,end)
    def test_forage_recomputes_threshold_after_loss(self):
        self.assertEqual(compute_attrition(8,False).final_sp,5) #8->6->5
        self.assertEqual(compute_attrition(9,False).final_sp,5) #9->7->5
    def test_no_identity_exemption_inferred(self):
        #Three SP can be ordinary infantry or a caller-selected exempt profile;
        #these flags are explicit because type/LOC legality isn't represented.
        self.assertEqual(compute_attrition(7,False,forage_exempt=True).final_sp,5)
        self.assertEqual(compute_attrition(7,False,normal_exempt=True).final_sp,5)
        self.assertEqual(compute_attrition(7,False,normal_exempt=True,forage_exempt=True).final_sp,7)
    def test_invalid_force_or_supply(self):
        for value in [-1,2.5,True]:
            with self.assertRaises(ValueError):compute_attrition(value,True)
        with self.assertRaises(ValueError):compute_attrition(3,'yes')

class StrategicWillExamples(unittest.TestCase):
    def test_printed_large_win_after_previous_loss_is_five(self):
        self.assertEqual(apply_gain(StrategicWill(100,'-'),3),StrategicWill(105,'+'))
    def test_printed_large_loss_after_previous_gain_is_eight(self):
        self.assertEqual(apply_loss(StrategicWill(100,'+'),5),StrategicWill(92,'-'))
    def test_same_direction_no_fortune_bonus(self):
        self.assertEqual(apply_gain(StrategicWill(100,'+'),3),StrategicWill(103,'+'))
        self.assertEqual(apply_loss(StrategicWill(100,'-'),5),StrategicWill(95,'-'))
    def test_known_opening_resource_free_sw_events(self):
        self.assertEqual(apply_gain(StrategicWill(100,'+'),1),StrategicWill(101,'+'))
        self.assertEqual(apply_loss(StrategicWill(100,'-'),1),StrategicWill(99,'-'))
    def test_ordered_destroyed_union_army_large_win(self):
        states=destroyed_army_large_battle_win(StrategicWill(100,'+'),'USA')
        self.assertEqual(states,(StrategicWill(100,'+'),StrategicWill(87,'-'),StrategicWill(92,'+')))
    def test_ordered_destroyed_confederate_army_large_win(self):
        states=destroyed_army_large_battle_win(StrategicWill(100,'-'),'CSA')
        self.assertEqual(states[-1],StrategicWill(100,'+')) #100-5+3+2
    def test_resource_destruction_has_separate_faction_directions(self):
        self.assertEqual(destroyed_resource(StrategicWill(100,'-'),StrategicWill(100,'+'),3),
                         (StrategicWill(105,'+'),StrategicWill(94,'-')))
    def test_no_premature_ending_or_clamp_within_supplied_step(self):
        #Arithmetic only: this sequence can cross0 then finish positive. Actual
        #17.21 ending is checked at its legal checkpoint, not by this primitive.
        states=apply_transactions(StrategicWill(1,'+'),[-1,4])
        self.assertEqual([s.value for s in states],[1,-3,3])
        self.assertEqual(len(states),3)
    def test_zero_does_not_flip_direction(self):
        state=StrategicWill(100,'-')
        self.assertEqual(apply_gain(state,0),state);self.assertEqual(apply_loss(state,0),state)
    def test_invalid_sw_inputs(self):
        for value in [1.5,True]:
            with self.assertRaises(ValueError):StrategicWill(value,'+')
        with self.assertRaises(ValueError):StrategicWill(100,'negative')
        with self.assertRaises(ValueError):apply_gain(StrategicWill(100,'+'),-1)

if __name__=='__main__':unittest.main(verbosity=2)
