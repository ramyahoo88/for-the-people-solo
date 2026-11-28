"""Real operator-record boundaries; not games or reinforcement bonuses."""
import unittest

from scripts.run_operator_pilot import apply_choice
from src.simulation.state import new_1861_state
from src.simulation.graph import MapGraph
from src.simulation.runner import attach_known_map_properties
from src.simulation.controller import initialize_dispatches,policy_view
from src.simulation.services import public_hash
from src.simulation.state import RulesBlocked
from scripts.operator_campaign_choices import RecordedCampaignChoices


class OperatorRecordTests(unittest.TestCase):
    def setUp(self):
        self.s=new_1861_state(1401);self.g=MapGraph.load()
        attach_known_map_properties(self.s,self.g);initialize_dispatches(self.s)
        #Declared constructed post-arrival position; these fixture infantry
        #are not being asserted as a played-game arrival or extra allowance.
        self.s.turn=2;self.s.phase='reinforcement_B_USA';self.s.current_side=None
        self.s.spaces['Washington, DC'].infantry['USA']=12
        self.s.spaces['Zanesville'].infantry['USA']=6
        self.choice={'side':'USA','public_view_hash':public_hash(policy_view(self.s,'USA')),
            'phase_choices':{'strategic':[{'origin':'Zanesville','destination':'Washington, DC',
                                         'infantry':3,'mode':'ordinary'}]}}

    def test_json_strategic_record_executes_actual_three_sp_transfer(self):
        infantry=self.s.total_infantry('USA');rng=self.s.dice_rng_state
        receipt=apply_choice(self.s,self.g,self.choice,'phase')
        self.assertEqual(receipt['action_id'],'reinforcement-B-USA')
        self.assertEqual(self.s.spaces['Zanesville'].infantry['USA'],3)
        self.assertEqual(self.s.spaces['Washington, DC'].infantry['USA'],15)
        self.assertEqual(self.s.total_infantry('USA'),infantry)
        self.assertEqual(len(self.s.used_strategic_infantry['USA']),3)
        self.assertEqual(self.s.phase,'reinforcement_B_CSA')
        self.assertEqual(self.s.dice_rng_state,rng)
        self.assertEqual(self.s.hands,{'USA':[],'CSA':[]})

    def test_bad_json_transfer_cannot_become_an_empty_default_or_partial_phase(self):
        before=self.s.canonical_hash()
        self.choice['phase_choices']['strategic'][0]['bonus_move']=True
        with self.assertRaises(TypeError):apply_choice(self.s,self.g,self.choice,'phase')
        self.assertEqual(self.s.canonical_hash(),before)

    def test_campaign_replay_uses_only_exact_public_position_and_component_ledger(self):
        view={'own_hand':[15],'opponent_card_count':2};ledger={'slots_used':1,'used_components':['general:Burnside']}
        row={'public_view_hash':public_hash(view),'ledger_hash':public_hash(ledger),
             'decision':{'kind':'CORPS','commander':'Butler','infantry':1}}
        selector=RecordedCampaignChoices([row])
        self.assertEqual(selector(view,ledger),row['decision']);selector.assert_exhausted()
        with self.assertRaises(RulesBlocked):selector(view,ledger)
        for changed_view,changed_ledger in [({'own_hand':[15],'opponent_card_count':1},ledger),
                                           (view,{'slots_used':1,'used_components':[]})]:
            with self.assertRaises(RulesBlocked):RecordedCampaignChoices([row])(changed_view,changed_ledger)

    def test_campaign_replay_cannot_skip_an_unconsumed_record(self):
        selector=RecordedCampaignChoices([{'decision':{'kind':'CORPS'}}])
        with self.assertRaises(RulesBlocked):selector.assert_exhausted()


if __name__=='__main__':unittest.main()
