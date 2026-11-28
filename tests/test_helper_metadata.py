"""Build/source binding checks for the offline companion, not game tests."""
from pathlib import Path
import importlib.util
import json
import re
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

    def test_player_references_handle_multiple_routines_and_word_boundaries(self):
        self.assertEqual(builder.player_text('PC_GAIN, PC_DENIAL; PC_GAINFUL stays.',
            {'PC_GAIN':2,'PC_DENIAL':3}),
            'target routine 2, target routine 3; PC_GAINFUL stays.')

    def test_html_routine_numbers_match_the_printed_guide_order(self):
        source=json.loads((ROOT/'data/event_policy.json').read_text())
        html=(ROOT/'output/For_the_People_Dispatch_Helper.html').read_text()
        payload=json.loads(re.search(r'const DATA=(.*?);\n',html).group(1))
        expected={key:i+1 for i,key in enumerate(source['selector_definitions'])}
        self.assertEqual(payload['selector_numbers'],expected)
        pattern=re.compile(r'\b('+'|'.join(map(re.escape,expected))+r')\b')
        for card,original in zip(payload['events'],source['cards']):
            self.assertEqual(card['number'],original['number'])
            for field in ('guidance','fallback','cleanup_override','source_caution'):
                if field not in card:continue
                self.assertIsNone(pattern.search(card[field]),(card['number'],field))
                for key in pattern.findall(original[field]):
                    self.assertIn('target routine '+str(expected[key]),card[field])
        for definition in payload['selectors'].values():
            self.assertIsNone(pattern.search(definition))

if __name__=='__main__':unittest.main(verbosity=2)
