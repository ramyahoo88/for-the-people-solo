#!/usr/bin/env python3
"""Independent manuscript/data regression contracts; not response-effect engine."""
from pathlib import Path
import json,unittest
ROOT=Path(__file__).resolve().parents[1]

class PrintedResponseAccounting(unittest.TestCase):
    def test_general_response_rule_preserves_explicit_card_draw(self):
        pay=(ROOT/'docs/REACTIONS.md').read_text().split('## Pay from the real hand',1)[1]
        self.assertIn('unless the actual card explicitly requires it',pay)
        self.assertIn('#130 Union Siege Guns',pay)
        self.assertIn('exactly once',pay)
        self.assertIn('without adding an activation or drawing a Dispatch',pay)
        self.assertIn('A legally drawn card joins the real hand',pay)
        self.assertIn('Remove it from the hand immediately',pay)
    def test_authoritative_card_and_existing_guide_require_one_draw(self):
        metadata=next(x for x in json.loads((ROOT/'data/module_cards.json').read_text()) if x['number']==130)
        guide=next(x for x in json.loads((ROOT/'data/event_policy.json').read_text())['cards'] if x['number']==130)
        self.assertEqual(metadata['event_disposition_prototype'],'Card Removed')
        self.assertEqual(metadata['image_sha256'],'d489a2b19e7547edc6dbef577f9659332abf641fb373a8216c74a22b0eb61629')
        self.assertTrue(guide['replacement_draw'])
        self.assertIn('printed replacement draw exactly once',guide['guidance'])
        receipt=json.loads((ROOT/'evidence/pass06/response_review_cases.json').read_text())
        self.assertEqual(receipt['cases'][0]['draws'],1)
        self.assertEqual(receipt['authority']['provided_face130_sha256'],metadata['image_sha256'])

if __name__=='__main__':unittest.main()
