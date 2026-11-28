"""Declared-legal same-effect card choices; not full-board decision tests."""
from pathlib import Path
import sys,unittest
from dataclasses import replace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from policy import PublicContext,Candidate,load_dispatches,choose

class CriticalResponseCases(unittest.TestCase):
    def options(self):
        one=Candidate('burn-response','FORT',1,'OC','Cincinnati',legal=True,payment_group='same-Cincinnati-fort')
        spare=replace(one,id='save-response',card_number=12)
        return [one,spare]
    def test_same_fort_can_keep_actual_cancellation_on_all_union_dispatches(self):
        ctx=PublicContext('USA',(1,12),cards_left=2,critical_response_ids=(1,))
        for d in load_dispatches():
            if d['side']=='USA':self.assertEqual(choose(ctx,d,self.options())[0].id,'save-response')
    def test_without_material_threat_lowest_adequate_oc_still_used(self):
        ctx=PublicContext('USA',(1,12),cards_left=2)
        d=next(d for d in load_dispatches() if d['side']=='USA')
        self.assertEqual(choose(ctx,d,self.options())[0].id,'burn-response')
    def test_protection_does_not_forbid_the_only_affordable_action(self):
        ctx=PublicContext('USA',(1,),cards_left=1,critical_response_ids=(1,))
        d=next(d for d in load_dispatches() if d['side']=='USA')
        self.assertEqual(choose(ctx,d,self.options()[:1])[0].id,'burn-response')
    def test_immediate_win_still_precedes_saved_response(self):
        ctx=PublicContext('USA',(1,12),cards_left=2,critical_response_ids=(1,))
        options=self.options();options[0]=replace(options[0],urgency=1,future_victory_certain=True)
        d=next(d for d in load_dispatches() if d['side']=='USA')
        self.assertEqual(choose(ctx,d,options)[0].id,'burn-response')
    def test_response_event_use_is_not_penalized(self):
        ctx=PublicContext('USA',(1,12),cards_left=2,critical_response_ids=(1,))
        event=replace(self.options()[0],use='EC',event_legal=True,urgency=2,purpose='SECURE')
        d=next(d for d in load_dispatches() if d['side']=='USA')
        self.assertEqual(choose(ctx,d,[event,self.options()[1]])[0].use,'EC')
    def test_different_actions_are_not_assumed_equivalent(self):
        ctx=PublicContext('USA',(1,12),cards_left=2,critical_response_ids=(1,))
        options=self.options();options[1]=replace(options[1],payment_group='different-action')
        d=next(d for d in load_dispatches() if d['side']=='USA')
        self.assertEqual(choose(ctx,d,options)[0].id,'burn-response')
    def test_no_unheld_or_enemy_or_normal_event_can_be_marked_response(self):
        d=next(d for d in load_dispatches() if d['side']=='USA')
        for hand,protected in [((12,),(1,)),((1,15),(15,)),((1,12),(12,))]:
            with self.assertRaises(ValueError):choose(PublicContext('USA',hand,cards_left=len(hand),critical_response_ids=protected),d,[])
    def test_franz_sigel_response_is_confederate_only(self):
        usa=next(d for d in load_dispatches() if d['side']=='USA')
        csa=next(d for d in load_dispatches() if d['side']=='CSA')
        with self.assertRaises(ValueError):choose(PublicContext('USA',(28,12),cards_left=2,critical_response_ids=(28,)),usa,[])
        result,_=choose(PublicContext('CSA',(28,12),cards_left=2,critical_response_ids=(28,)),csa,[])
        self.assertIsNone(result)
    def test_premature_expiry_downgrade_uses_same_ordinary_payment_rule(self):
        ctx=PublicContext('USA',(1,12),cards_left=2,opponent_cards_left=5,critical_response_ids=(1,))
        d=next(d for d in load_dispatches() if d['side']=='USA')
        options=[replace(c,urgency=4) for c in self.options()]
        self.assertEqual(choose(ctx,d,options)[0].id,'save-response')

if __name__=='__main__':unittest.main(verbosity=2)
