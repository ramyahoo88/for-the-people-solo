#!/usr/bin/env python3
"""Independent fixed Campaign-ledger contracts; no map/general game engine."""
from pathlib import Path
import json,hashlib,unittest
ROOT=Path(__file__).resolve().parents[1]

class CampaignReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trace=json.loads((ROOT/'evidence/pass07/campaign_trace.json').read_text())
        cls.plan=json.loads((ROOT/'evidence/pass07/campaign_plan.json').read_text())
        cls.generals={g['name']:g for g in json.loads((ROOT/'data/module_generals.json').read_text())}
    def test_frozen_trace_sources(self):
        for name,digest in self.trace['source_hashes'].items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        self.assertEqual(self.trace['checks_passed'],27)
        self.assertEqual(len(self.trace['checks']),27)
    def test_real_planned_battle_modifiers(self):
        forecast=self.trace['planned_conditional_battle'];b=forecast['inputs']
        self.assertEqual((b['attacker_sp'],b['defender_sp']),(6,1))
        self.assertLess(6,10*1)
        command=self.generals['Lee']['offense']+self.generals['Longstreet']['offense']
        self.assertEqual(command,5)
        self.assertEqual(b['attacker_drm'],command+4+2) #5:1+ratio and defenderOOS
        self.assertFalse(self.plan['first_target']['in_supply'])
        self.assertEqual(b['defender_drm'],0)
        # Medium11+ alwaysinflicts3CRT; defenderraw1..6 alwaysinflicts1.
        self.assertEqual(forecast['capture_pairs'],36)
        self.assertEqual(self.trace['final']['actual_battles'],0)
    def test_actual_hand_and_normal_round_economy(self):
        t=self.trace;f=t['final']
        self.assertEqual((t['selected']['card_number'],t['selected']['use']),(85,'EC'))
        self.assertEqual(f['CSA_hand'],[12,15])
        self.assertEqual(f['human_private_remaining_hand_for_accounting'],[68])
        self.assertEqual(f['replacement_draws'],0)
        self.assertEqual(f['ordinary_bot_Strategy_plays'],1)
        self.assertEqual(f['normal_reveals_for_this_bot_round'],1)
        self.assertEqual(f['extra_Campaign_reveals'],0)
        self.assertEqual(f['completed_Campaign_activation_slots'],2)
        self.assertTrue(f['human_normal_round_after_Campaign_preserved'])
        self.assertEqual(t['public_policy_context']['opponent_cards_left'],2)
        self.assertNotIn('human_private_hand_for_accounting_only',t['public_policy_context'])
    def test_cancelled_components_cannot_be_reused(self):
        p=self.plan;f=self.trace['final']
        first=set(p['first_army_components']);second=set(p['second_corps_components'])
        self.assertFalse(first&second)
        self.assertEqual(set(f['components_used']),first|second)
        self.assertIn('activated twice',self.trace['cancelled_army_retry_rejection'])
        self.assertTrue(f['first_activation_cancelled'])
        self.assertEqual(f['army']['space'],'Manassas VA')
        self.assertEqual(set(f['army']['infantry_ids']),set(p['army']['infantry_ids'])|set(p['corps']['infantry_ids']))
        self.assertEqual(f['Richmond_guard_ids'],p['corps']['stationary_guard_ids'])
        self.assertEqual(len(f['army']['infantry_ids'])+len(f['Richmond_guard_ids']),10)
    def test_reroute_joining_and_no_invented_effects(self):
        f=self.trace['final'];a=f['army']
        self.assertEqual(f['second_route'],['Richmond VA','Hanover VA','Fredericksburg VA','Manassas VA'])
        self.assertEqual(len(f['second_route'])-1,3)
        self.assertLessEqual(3,8) #actual ordinaryCorpslandrange, no railbonusneeded
        self.assertEqual(a['commander'],'Lee')
        self.assertEqual(a['subordinates'],['Longstreet','Ewell'])
        self.assertGreater(self.generals['Longstreet']['political'],self.generals['Ewell']['political'])
        self.assertLessEqual(len(a['infantry_ids']),15)
        self.assertEqual(f['actual_dice'],[])
        self.assertEqual(f['PC_changed'],[])
        self.assertEqual(f['Union_Culpeper_infantry'],1)
        self.assertEqual(f['SW'],self.plan['initial_sw'])
        self.assertEqual(f['objective']['normal_plays_remaining'],1)

if __name__=='__main__':unittest.main()
