"""Independent fixed arithmetic examples; no map/eligibility/victory oracle."""
from pathlib import Path
import sys,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from phase_math import StrategicWill,apply_transactions,apply_gain,apply_loss,compute_attrition,destroyed_resource

class IndependentPhaseReview(unittest.TestCase):
    def test_same_step_order_is_preserved_not_sorted(self):
        #12.4 permits the affected player to order simultaneous step effects.
        #100(+) -1 =>96(-), then+1=>99(+). Reverse gives101(+) then97(-).
        first=apply_transactions(StrategicWill(100,'+'),[-1,1])
        reverse=apply_transactions(StrategicWill(100,'+'),[1,-1])
        self.assertEqual([(x.value,x.direction) for x in first],[(100,'+'),(96,'-'),(99,'+')])
        self.assertEqual([(x.value,x.direction) for x in reverse],[(100,'+'),(101,'+'),(97,'-')])
    def test_fort_bonus_after_new_resource_has_no_second_direction_flip(self):
        #12.2 resource3 then12.11 fort1; each actual effect supplied once.
        u,c=destroyed_resource(StrategicWill(100,'-'),StrategicWill(30,'+'),3)
        self.assertEqual((u,c),(StrategicWill(105,'+'),StrategicWill(24,'-')))
        self.assertEqual((apply_gain(u,1),apply_loss(c,1)),(StrategicWill(106,'+'),StrategicWill(23,'-')))
    def test_forage_at_six_after_normal_uses_one_not_two(self):
        #9.1/9.2:8->6->5; forage is assessed on changed strength6.
        r=compute_attrition(8,False)
        self.assertEqual((r.after_normal,r.forage_loss,r.final_sp),(6,1,5))
    def test_forage_at_seven_after_normal_uses_two(self):
        #9.1/9.2:9->7->5, unlike previous boundary.
        r=compute_attrition(9,False)
        self.assertEqual((r.after_normal,r.forage_loss,r.final_sp),(7,2,5))
    def test_force_identity_is_not_inferred_from_numeric_strength(self):
        #Caller explicitly controls ambiguous forage exemption; not a ruling
        #that a particular cavalry/coastal-fort position qualifies for it.
        r=compute_attrition(7,False,forage_exempt=True)
        self.assertEqual((r.normal_loss,r.forage_loss,r.final_sp),(2,0,5))
    def test_arithmetic_never_clamps_or_invents_victory(self):
        #A caller must stop at the actual game checkpoint. This only exposes
        #each numeric result; it is not permission to continue a finished game.
        r=apply_transactions(StrategicWill(2,'+'),[-3])
        self.assertEqual(r[-1],StrategicWill(-4,'-'))
        self.assertEqual(len(r),2)

if __name__=='__main__':unittest.main(verbosity=2)
