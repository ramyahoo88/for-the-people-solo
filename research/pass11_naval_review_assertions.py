"""Independent bounded review of the completed pass11 naval trace.

Source legality and the absence of threats are manually reviewed. These checks
do not generate routes or certify a complete game. Writes reviewer-owned files.
"""
from contextlib import redirect_stdout
from dataclasses import replace
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import StringIO
from pathlib import Path
import argparse
import json
import random
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.combat import Battle, resolve_roll
from src.phase_math import StrategicWill, apply_gain, apply_loss
from src.policy import Candidate, DispatchDeck, PublicContext, choose, load_cards, load_dispatches

AUTHOR = ROOT / 'evidence/pass11/naval_trace.json'
REPRO = ROOT / 'evidence/pass11/naval_review_reproduction.json'
RECEIPT = ROOT / 'evidence/pass11/naval_review_receipt.json'
COMPONENT_RECEIPT = ROOT / 'evidence/pass11/naval_review_components.json'


class NavalReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trace = json.loads(AUTHOR.read_text())
        cls.cards = load_cards()
        cls.dispatches = {x['id']: x for x in load_dispatches()}

    def test_reproduction_matches_completed_receipt(self):
        spec = spec_from_file_location('reviewed_naval_trace', ROOT / 'scripts/pass11_naval_trace.py')
        mod = module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.OUT = REPRO
        with redirect_stdout(StringIO()):
            mod.main()
        self.assertEqual(json.loads(REPRO.read_text()), self.trace)

    def test_seed_uses_actual_shuffled_prefix_and_paid_round_history(self):
        ids = [f'USA-{n:02}' for n in range(1, 25)]
        random.Random(6).shuffle(ids)
        expected = [ids.pop() for _ in range(6)]
        self.assertEqual(expected, ['USA-19', 'USA-03', 'USA-16', 'USA-09', 'USA-02', 'USA-01'])
        observed = DispatchDeck('USA', 6)
        self.assertEqual([observed.reveal() for _ in range(6)], expected)
        self.assertEqual(self.trace['dispatch_rng']['prior_observed_draws'] +
                         self.trace['dispatch_rng']['observed_trace_draws'], expected)

    def test_actual_faces_agree_with_payment_metadata(self):
        # The reviewer visually read these supplied card faces: 3OC/1OC/3OC.
        zpath = ROOT.parent / 'upload/For_the_People_3.5.vmod.zip'
        with zipfile.ZipFile(zpath) as z:
            for n, ops in [(12, 3), (15, 1), (17, 3)]:
                card = self.cards[n]
                self.assertEqual(card['ops'], ops)
                self.assertEqual(card['event_side'], 'CSA')
                self.assertEqual(sha256(z.read(f'images/{n:03}.png')).hexdigest(), card['image_sha256'])

    def test_candidate_order_does_not_change_target_or_payment(self):
        candidates = [Candidate(**x) for x in self.trace['first_candidates']]
        context = PublicContext('USA', (12, 15, 17), strategy_round=4, cards_left=3, opponent_cards_left=0)
        for supplied in [candidates, list(reversed(candidates))]:
            selected, _ = choose(context, self.dispatches['USA-02'], supplied)
            self.assertEqual((selected.purpose, selected.target, selected.card_number), ('NAVAL', 'Fort Fisher', 12))
        naval = [x for x in candidates if x.purpose == 'NAVAL']
        self.assertEqual({x.target for x in naval}, {'Fort Fisher', 'Fort Pulaski'})

    def test_one_oc_cannot_pay_for_the_same_naval_move(self):
        candidates = [Candidate(**x) for x in self.trace['first_candidates']]
        base = next(x for x in candidates if x.purpose == 'NAVAL')
        underpaid = replace(base, id='review-underpaid-naval', card_number=15)
        context = PublicContext('USA', (12, 15, 17), strategy_round=4, cards_left=3, opponent_cards_left=0)
        selected, report = choose(context, self.dispatches['USA-02'], [underpaid] + candidates)
        self.assertIn(underpaid.id, report['rejected'])
        self.assertNotEqual(selected.id, underpaid.id)

    def test_source_crt_range_requires_one_loss_and_one_survivor(self):
        # Printed p34: Small Att rows3-8 are all1; Def rows5-10 are1/1*.
        # The minimum and maximum modified dice lie wholly in those ranges.
        self.assertEqual((1 + 2, 6 + 2, 1 + 4, 6 + 4), (3, 8, 5, 10))
        for carried in [1, 2]:
            battle = Battle(carried, 0, 4, 2, defender_fort=True, naval=True, attacker_force='division')
            for a in range(1, 7):
                for d in range(1, 7):
                    r = resolve_roll(battle, a, d)
                    self.assertEqual((r['raw_crt_against_attacker'], r['raw_crt_against_defender']), (1, 1))
                    self.assertEqual(r['attacker_sp_before_retreat'], carried - 1)
                    self.assertEqual(r['occupation'], 'attacker' if carried == 2 else 'defender')
                    self.assertFalse(r['may_continue_before_other_checks'])
        self.assertEqual(self.trace['battle']['inputs']['attacker_force'], 'division')

    def test_actual_dice_sp_transaction_and_no_immediate_capture(self):
        landed = self.trace['after_landing']
        result = resolve_roll(Battle(2, 0, 4, 2, defender_fort=True, naval=True,
                                   attacker_force='division'), 1, 2)
        self.assertEqual(result['attacker_sp_before_retreat'], 1)
        self.assertEqual(landed['infantry']['Fort Fisher'], result['attacker_sp_before_retreat'])
        self.assertEqual(landed['infantry']['Fort Monroe'], 0)
        self.assertEqual(landed['casualties']['USA'] + sum(landed['infantry'].values()), 2)
        self.assertEqual(landed['pcs']['Fort Fisher'], 'CSA')
        self.assertEqual(landed['sw'], self.trace['initial']['sw'])
        self.assertFalse(landed['naval_entry_into_wilmington_allowed'])

    def test_second_play_pays_one_real_card_and_changes_only_fort_control(self):
        landed, final = self.trace['after_landing'], self.trace['final']
        context = PublicContext('USA', tuple(landed['hand']), strategy_round=5,
            cards_left=2, opponent_cards_left=0, objective='Fort Fisher', objective_plays_remaining=1)
        candidates = [Candidate(**x) for x in self.trace['second_candidates']]
        selected, _ = choose(context, self.dispatches['USA-01'], list(reversed(candidates)))
        self.assertEqual((selected.target, selected.use, selected.card_number), ('Fort Fisher', 'OC', 15))
        self.assertEqual(final['hand'], [n for n in landed['hand'] if n != selected.card_number])
        self.assertEqual(final['strategy_discard'], landed['strategy_discard'] + [selected.card_number])
        self.assertEqual(final['infantry'], landed['infantry'])
        changed = {s for s in final['pcs'] if final['pcs'][s] != landed['pcs'][s]}
        self.assertEqual(changed, {'Fort Fisher'})
        self.assertEqual(final['pcs']['Wilmington'], 'CSA')
        self.assertEqual(final['hand'], [17])
        self.assertIsNone(final['objective'])

    def test_sw_change_uses_real_fort_transaction_and_each_direction(self):
        # Independently fixed from12.11 base1 and12.4 direction bonuses2/3.
        self.assertEqual(apply_gain(StrategicWill(98, '-'), 1), StrategicWill(98 + 1 + 2, '+'))
        self.assertEqual(apply_gain(StrategicWill(98, '+'), 1), StrategicWill(98 + 1, '+'))
        self.assertEqual(apply_loss(StrategicWill(100, '+'), 1), StrategicWill(100 - 1 - 3, '-'))
        self.assertEqual(apply_loss(StrategicWill(100, '-'), 1), StrategicWill(100 - 1, '-'))
        self.assertEqual(self.trace['final']['sw'], {'USA': {'value': 101, 'direction': '+'},
                                                  'CSA': {'value': 96, 'direction': '-'}})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--components-only', action='store_true',
        help='Run eight packaged component checks; exclude the original ZIP face audit and write a separate receipt.')
    args = parser.parse_args()
    if not args.components_only:
        for required in [ROOT.parent / 'upload/For_the_People_3.5.vmod.zip', ROOT / 'research/rules_2024.pdf']:
            if not required.is_file():
                parser.error(f'Strict original-source audit requires {required}; use --components-only for the eight packaged checks.')
    test_names = unittest.defaultTestLoader.getTestCaseNames(NavalReview)
    excluded = ['test_actual_faces_agree_with_payment_metadata'] if args.components_only else []
    suite = unittest.TestSuite(NavalReview(name) for name in test_names if name not in excluded)
    stream = StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    paths = ['scripts/pass11_naval_trace.py', 'research/pass11_naval.md',
             'evidence/pass11/naval_trace.json', 'src/policy.py', 'src/combat.py',
             'src/phase_math.py', 'data/dispatch_decks.json', 'data/module_cards.json',
             'data/rules_profile.json']
    if not args.components_only or (ROOT / 'research/rules_2024.pdf').is_file():
        paths.append('research/rules_2024.pdf')
    if args.components_only:
        paths += ['research/pass11_naval_review_assertions.py', 'research/pass11_naval_review.md',
                  'evidence/pass11/naval_review_receipt.json']
    receipt = {'reviewed_at_utc': __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),
               'tests_run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
               'results': stream.getvalue(),
               'reviewed_sha256': {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in paths},
               'mode': 'components-only' if args.components_only else 'strict-original-sources',
               'fresh_commercial_source_audit': False,
               'excluded_tests': excluded,
               'manual_source_checks': [] if args.components_only else ['Official2024 rendered printed pp8 and34; searchable pp7,24,27-29,35,39-40',
                  'Supplied actual card faces12/15/17, and original map coastal strip, visually read',
                  'LOC rests on6.11/6.61/6.62.4/8.2 plus explicit pp7-8 Pulaski conversion witness; not8.3 immunity alone'],
               'limits': ['Bounded two-play constructed position; no full-history reachability or all-action enumeration',
                          'No full rules/route/supply oracle or complete game tested',
                          'Commercial visual-source files temporary; no deliverable imagery copied'],
               'complete_games': 0, 'physical_trials': 0}
    if args.components_only:
        receipt['scope'] = ('Eight packaged component checks only; original ZIP face test excluded, not skipped. '
                            'No fresh commercial-source or visual audit. Retained nine-test original review is separate.')
        receipt['commercial_pdf_hash'] = ('Locally present PDF hashed only; no new source inspection.'
            if (ROOT / 'research/rules_2024.pdf').is_file() else 'Commercial PDF absent; omitted from this receipt hashes.')
    else:
        receipt['scope'] = ('Nine strict tests with original supplied ZIP and rules PDF required. '
                            'Manual visual-source observations describe the recorded review, not an automated fresh visual inspection.')
    output_receipt = COMPONENT_RECEIPT if args.components_only else RECEIPT
    output_receipt.write_text(json.dumps(receipt, indent=2) + '\n')
    print(stream.getvalue())
    sys.exit(0 if result.wasSuccessful() else 1)
