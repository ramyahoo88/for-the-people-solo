"""Build/source binding checks for the offline companion, not game tests."""
from pathlib import Path
import importlib.util
import json
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('helper_builder',ROOT/'scripts/build_helper.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)

class HelperMetadata(unittest.TestCase):
    def test_two_independent_builds_are_byte_identical(self):
        with tempfile.TemporaryDirectory() as temp:
            a=Path(temp)/'a.html';b=Path(temp)/'b.html'
            first=builder.build(a);second=builder.build(b)
            self.assertEqual(a.read_bytes(),b.read_bytes())
            self.assertEqual(first['sha256'],second['sha256'])

    def test_shipped_html_is_exact_current_source_build(self):
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'helper.html';builder.build(output)
            self.assertEqual(output.read_bytes(),(ROOT/'output/For_the_People_Dispatch_Helper.html').read_bytes())

    def test_all130_actual_card_numbers_have_original_guidance(self):
        data=json.loads((ROOT/'data/event_policy.json').read_text())
        self.assertEqual(sorted(c['number'] for c in data['cards']),list(range(1,131)))
        for card in data['cards']:
            self.assertTrue(card['guidance'])
            self.assertIn(card['target_selector'],data['selector_definitions'])

if __name__=='__main__':unittest.main(verbosity=2)
