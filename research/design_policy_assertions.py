"""Independent policy-contract regression assertions from design audit.
Run: python3 research/design_policy_assertions.py
Some intentionally fail against the audited prototype; they encode the cited
specification or human-rule requirement, not claims about full route legality.
"""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.policy import PublicContext, Candidate, DispatchDeck, choose, load_cards, load_dispatches

CARDS=load_cards()
BASE=next(d for d in load_dispatches() if d['id']=='USA-01')

def cx(hand,mandatory=()):
    return PublicContext('USA',tuple(hand),tuple(mandatory),cards_left=len(hand))

def oc(n, **kw):
    return Candidate(f'oc-{n}','POLITICS',n,'OC','Grafton',legal=True,minimum_ops=1,**kw)

class PolicyAudit(unittest.TestCase):
    def test_qualified_emancipation_precedes_foreign_intervention(self):
        d={**BASE,'tie_direction':'descending'}
        candidates=[Candidate(str(n),'EVENT',n,'EC','mandatory',legal=True,event_legal=True,urgency=0) for n in [81,82]]
        selected,_=choose(cx((81,82),(81,82)),d,candidates,CARDS)
        self.assertEqual(selected.card_number,81,'4.41 first-opportunity Emancipation overrides Dispatch tie order')

    def test_compulsory_event_cannot_be_rejected_for_unsafe_position(self):
        c=Candidate('ep','EVENT',81,'EC','mandatory',legal=True,event_legal=True,urgency=0,leaves_immediate_defeat=True)
        selected,_=choose(cx((81,),(81,)),BASE,[c],CARDS)
        self.assertIsNotNone(selected,'Strategy safety cannot veto a compulsory rule instruction')

    def test_no_pass_when_defeat_is_unavoidable(self):
        c=Candidate('discard','POLITICS',1,'DISCARD','none',legal=True,leaves_immediate_defeat=True)
        selected,_=choose(cx((1,)),BASE,[c],CARDS)
        self.assertIsNotNone(selected,'4.23 still requires legal play/discard in a lost position')

    def test_ordinary_oc_spending_uses_lowest_adequate_ops_first(self):
        selected,_=choose(cx((1,12)),BASE,[oc(1,event_usefulness=1),oc(12)],CARDS)
        self.assertEqual(selected.card_number,1,'Spec6 says lowest adequate OC before equal-cost preservation ties')

    def test_same_cost_enemy_event_precedes_useless_own_event(self):
        selected,_=choose(cx((1,15)),BASE,[oc(1),oc(15)],CARDS)
        self.assertEqual(selected.card_number,15,'Spec6: enemy event before presently useless own event')

    def test_saved_empty_deck_is_not_reinitialized(self):
        d=DispatchDeck('USA',123)
        for _ in range(24):d.reveal()
        saved=d.snapshot();r=DispatchDeck.restore(saved)
        self.assertEqual(r.draw_pile,[])
        self.assertEqual(r.snapshot(),saved)
        self.assertEqual(r.reveal(),d.reveal())
        self.assertEqual(r.snapshot(),d.snapshot())

    def test_campaign_purpose_requires_campaign_event_even_with_empty_moves(self):
        c=Candidate('not-campaign','CAMPAIGN',1,'EC','none',legal=True,event_legal=True)
        selected,_=choose(cx((1,)),BASE,[c],CARDS)
        self.assertIsNone(selected,'Campaign title check must not be bypassed by an empty payload')

    def test_true_descending_prefix_tie(self):
        d={**BASE,'tie_direction':'descending'}
        a=replace(oc(1),id='a',target='Dover')
        b=replace(oc(1),id='b',target='Dover East')
        selected,_=choose(cx((1,)),d,[a,b],CARDS)
        self.assertEqual(selected.target,'Dover East')

if __name__=='__main__':unittest.main(verbosity=2)
