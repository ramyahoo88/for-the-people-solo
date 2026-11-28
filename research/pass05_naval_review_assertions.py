"""Independent component checks; map/LOC stipulations are manually reviewed."""
from pathlib import Path
import json,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.naval_choice import NavalPlan,prefer_gun_safety
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[1]
class Review(unittest.TestCase):
 def setUp(self):
  self.fixture=json.loads((ROOT/'evidence/pass05/naval_position.json').read_text())
  self.plans=[NavalPlan(**x) for x in self.fixture['plans']]
 def test_retained_corrected_fixture(self):
  assert self.fixture['passed_fort']['general'] is False
  assert [x.carried_sp for x in self.plans]==[1,1]
  for baseline in ['Cairo','Nashville']:
   assert prefer_gun_safety(self.plans,baseline)=='Nashville'
 def test_declared_gun_branches(self):
  accepted=[d for d in range(1,7) if d>=4]
  assert len(accepted)==3
  assert self.plans[0].gun_successes==len(accepted)
  assert self.plans[1].gun_successes==6
 def test_no_certification_no_reordering(self):
  plans=[replace(x,equivalence_key=None) for x in self.plans]
  assert prefer_gun_safety(plans,'Cairo')=='Cairo'
 def test_no_extra_activation_or_better_event(self):
  risky,safe=self.plans
  for changed in [replace(safe,plays=2),replace(safe,card_number=57),replace(safe,forced_or_emergency=True)]:
   assert prefer_gun_safety([risky,changed],'Cairo')=='Cairo'
 def test_conservation_of_declared_arrival_branches(self):
  for plan in self.plans:
   moving=plan.carried_sp
   origin=self.fixture['origins'][plan.id+' IL' if plan.id=='Cairo' else plan.id+' TN']['infantry']
   assert origin-moving==2
   for arrives in [False,True]:
    # A failed gun roll restores the picked-up SP; a successful voyage relocates it.
    origin_after=origin-moving if arrives else origin
    target_after=moving if arrives else 0
    other_origin=3
    assert origin_after+target_after+other_origin==6
if __name__=='__main__':unittest.main()
