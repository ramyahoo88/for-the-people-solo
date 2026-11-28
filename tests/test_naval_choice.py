import unittest
from dataclasses import replace
from src.naval_choice import NavalPlan,prefer_gun_safety

class NavalChoiceTests(unittest.TestCase):
    def setUp(self):
        self.risky=NavalPlan('Cairo','Clarksville TN',12,1,1,1,36,3,True,'occupy-Clarksville',True)
        self.safe=replace(self.risky,id='Nashville',gun_successes=6,requires_gun_roll=False)
    def test_unopposed_same_objective_no_roll_preferred(self):
        self.assertEqual(prefer_gun_safety([self.risky,self.safe],'Cairo'),'Nashville')
    def test_equal_gun_odds_keep_baseline(self):
        self.assertEqual(prefer_gun_safety([self.risky,replace(self.risky,id='Other')],'Cairo'),'Cairo')
    def test_supplied_modified_gun_face_counts(self):
        for successes in (4,5):
            other=replace(self.risky,id='Other',gun_successes=successes)
            self.assertEqual(prefer_gun_safety([self.risky,other],'Cairo'),'Other')
    def test_material_priorities_are_not_overridden(self):
        for change in [dict(target='Dover TN'),dict(card_number=83),dict(plays=2),dict(carried_sp=2),dict(exposed_sp=2),dict(conditional_favorable_pairs=30),dict(equivalence_key='other-effect'),dict(legal_and_screened=False),dict(forced_or_emergency=True)]:
            self.assertEqual(prefer_gun_safety([self.risky,replace(self.safe,**change)],'Cairo'),'Cairo',change)
    def test_no_certificate_means_keep_baseline(self):
        a=replace(self.risky,equivalence_key=None);b=replace(self.safe,equivalence_key=None)
        self.assertEqual(prefer_gun_safety([a,b],'Cairo'),'Cairo')
    def test_emergency_keeps_baseline(self):
        a=replace(self.risky,forced_or_emergency=True)
        self.assertEqual(prefer_gun_safety([a,self.safe],'Cairo'),'Cairo')
    def test_invalid_probability_rejected(self):
        for change in [dict(gun_successes=7),dict(gun_successes=-1),dict(conditional_favorable_pairs=37),dict(requires_gun_roll=False)]:
            with self.assertRaises(ValueError):replace(self.risky,**change)
    def test_invalid_baseline_rejected(self):
        with self.assertRaises(ValueError):prefer_gun_safety([self.risky],'missing')
        with self.assertRaises(ValueError):prefer_gun_safety([self.risky,self.risky],'Cairo')
        with self.assertRaises(ValueError):prefer_gun_safety([replace(self.risky,legal_and_screened=False)],'Cairo')
