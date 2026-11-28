"""Read-only independent checks of retained restricted-turn ledger facts."""
from pathlib import Path
import json,unittest
ROOT=Path(__file__).resolve().parents[1]
class RetainedPilotChecks(unittest.TestCase):
 def test_retained_turns_have_legal_card_accounting_and_printed_numeric_endpoints(self):
  for seed in [32001,32002]:
   x=json.loads((ROOT/f'evidence/pass03/generated_turn_{seed}.json').read_text())
   plays=x['decisions'];self.assertEqual(len(plays),8)
   self.assertEqual([p['side'] for p in plays],['USA','CSA']*4)
   self.assertEqual(len({p['selected']['card_number'] for p in plays}),8)
   for p in plays:
    self.assertIn(p['selected']['card_number'],p['context']['own_hand'])
    self.assertIn(p['selected']['id'],{c['id'] for c in p['candidates']})
    self.assertNotIn('opponent_hand',p['context'])
    for side,expected in [('USA',19),('CSA',13)]:self.assertEqual(sum(p['after']['infantry'][side].values()),expected)
   self.assertEqual(x['final']['SW'],{'USA':{'value':104,'direction':'+'},'CSA':{'value':100,'direction':'+'}})
   self.assertEqual({s:sum(v.values()) for s,v in x['final']['infantry'].items()},{'USA':18,'CSA':12})
   self.assertEqual(x['final']['state_control'],{'West Virginia':'USA'})
   self.assertEqual(x['final']['blockade'],0)
   self.assertTrue(all(not h for h in plays[-1]['remaining_private_hands_for_reproduction'].values()))
   self.assertIn(43,x['discarded_strategy_card_ids']) # used OC, not its removable EC
   self.assertIn(68,x['discarded_strategy_card_ids'])
   self.assertEqual(42 in x['removed_strategy_cards'],seed==32002)
   pc1=x['phase_ledger'][0]['board']['pc']
   self.assertGreaterEqual(sum(pc1.get(p)=='USA' for p in ['Wheeling WV','Grafton WV','Franklin WV','Parkersburg WV','Weston WV','Lewisburg WV','Charleston WV']),4)
if __name__=='__main__':unittest.main(verbosity=2)
