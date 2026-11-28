"""Focused independent ranking checks, not full legal-game simulations."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
import importlib.util

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from policy import Candidate,PublicContext,choose,load_dispatches,load_cards

if '--baseline' in sys.argv:
    sys.argv.remove('--baseline')
    baseline=ROOT/'evidence/pass01/policy_before.py'
    spec=importlib.util.spec_from_file_location('retention_baseline',baseline)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    def choose(context,dispatch,candidates):
        return module.choose(context,dispatch,candidates,cards=load_cards())


class RetentionAudit(unittest.TestCase):
    def setUp(self):
        self.dispatch=next(c for c in load_dispatches() if c['id']=='USA-01')

    def test_discard_cannot_claim_live_objective_followthrough(self):
        ctx=PublicContext('USA',(1,15),cards_left=2,objective='Nashville',objective_plays_remaining=1)
        discard=Candidate('discard',purpose='POLITICS',card_number=1,use='DISCARD',
            target='Nashville',legal=True,meaningful=False)
        useful=Candidate('useful-pc',purpose='POLITICS',card_number=15,use='OC',
            target='Grafton',legal=True,meaningful=True)
        result,_=choose(ctx,self.dispatch,[discard,useful])
        self.assertEqual(result.id,'useful-pc')

    def test_no_objective_does_not_prefer_discard(self):
        ctx=PublicContext('USA',(1,15),cards_left=2)
        discard=Candidate('discard',purpose='POLITICS',card_number=1,use='DISCARD',
            target='',legal=True,meaningful=False)
        useful=Candidate('useful',purpose='POLITICS',card_number=15,use='OC',target='Grafton',legal=True)
        result,_=choose(ctx,self.dispatch,[discard,useful])
        self.assertEqual(result.id,'useful')

    def test_equal_cost_protected_card_is_saved(self):
        # #12 Cabinet Intrigue and#83 Major Campaign are both3OC. Reserving
        #83's future EC is useful; this verifies the existing flag tie-break.
        ctx=PublicContext('USA',(12,83),cards_left=2)
        base=Candidate('spare',purpose='POLITICS',card_number=12,use='OC',target='Grafton',legal=True)
        reserve=replace(base,id='reserved',card_number=83,preserve_for_objective=True)
        result,_=choose(ctx,self.dispatch,[reserve,base])
        self.assertEqual(result.id,'spare')

    def test_ordinary_lowest_adequate_ops_still_has_priority(self):
        ctx=PublicContext('USA',(1,12),cards_left=2)
        one=Candidate('one',purpose='POLITICS',card_number=1,use='OC',target='Grafton',legal=True)
        three=replace(one,id='three',card_number=12)
        result,_=choose(ctx,self.dispatch,[three,one])
        self.assertEqual(result.id,'one')


if __name__=='__main__':unittest.main(verbosity=2)
