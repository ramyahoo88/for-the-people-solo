#!/usr/bin/env python3
"""Independent fixed-trace ledger/CRT assertions; no full game or route engine."""
from pathlib import Path
import json,hashlib,unittest
ROOT=Path(__file__).resolve().parents[1]

class MilitaryTraceReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trace=json.loads((ROOT/'evidence/pass06/military_trace.json').read_text())
        cls.plan=json.loads((ROOT/'evidence/pass06/military_plan.json').read_text())
    def test_frozen_source_record(self):
        for name,digest in self.trace['source_hashes'].items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        self.assertEqual(self.trace['checks_passed'],30)
        self.assertEqual(self.trace['checks_passed'],len(self.trace['checks']))
    def test_manual_protected_resource_forecast(self):
        # Independently read 2024p34: at DRM9 every attacker die is10+, so3*.
        # Defender DRM4 yields Attloss1,1,2,3,3,3. Resource disables tie star.
        wins=sum(3>loss for _ in range(6) for loss in [1,1,2,3,3,3])
        self.assertEqual(wins,18)
        forecast=self.trace['conditional_forecast']
        self.assertEqual(forecast['inputs']['attacker_drm'],9)
        self.assertEqual(forecast['inputs']['defender_drm'],4)
        self.assertTrue(forecast['inputs']['resource_or_capital'])
        self.assertEqual(forecast['capture_pairs'],wins)
    def test_fixed_battle_and_sp_ledger(self):
        b=self.trace['battle_outcome'];f=self.trace['final']
        self.assertEqual((b['attacker_modified'],b['defender_modified']),(10,5))
        self.assertEqual((b['raw_crt_against_attacker'],b['raw_crt_against_defender']),(1,3))
        self.assertTrue(b['asterisk_printed']);self.assertFalse(b['asterisk_effective'])
        self.assertEqual(f['union_infantry'],{'Nashville TN':5,'Dover TN':1})
        self.assertEqual(f['confederate_infantry'],{'Murfreesboro TN':1,'Chattanooga TN':1})
        self.assertEqual(sum(f['union_infantry'].values())+sum(f['confederate_infantry'].values()),12-1-3)
    def test_actual_hand_and_interception_economy(self):
        t=self.trace;f=t['final']
        self.assertEqual(t['selected']['card_number'],15);self.assertEqual(t['selected']['use'],'OC')
        self.assertEqual(f['union_hand'],[12,68])
        self.assertEqual(f['opponent_cards_spent'],0)
        self.assertEqual(f['interception_attempts_used'],1)
        self.assertEqual(self.plan['confederate_interceptor']['infantry'],4)
    def test_casualty_and_forced_stop_not_conversion(self):
        t=self.trace;f=t['final']
        self.assertEqual((t['fixed_dice']['attacker_general_casualty'],t['fixed_dice']['defender_general_casualty']),(4,4))
        self.assertEqual(f['general_casualty_rolls'],2)
        self.assertEqual(f['union_generals']['Nashville TN'],['Grant','Sherman','Thomas'])
        self.assertEqual(f['union_elite_markers'],1)
        self.assertLess(6,2*4)
        self.assertTrue(f['activation_ended_by_battle_rule'])
        self.assertEqual(f['nominal_movement_allowance_remaining'],5)
        self.assertFalse(f['army_conversion_performed']);self.assertFalse(f['resource_destroyed'])
        self.assertEqual(f['pc']['Nashville TN'],'CSA')
        self.assertEqual(f['sw'],{'USA':[100,'+'],'CSA':[100,'-']})

if __name__=='__main__':unittest.main()
