from copy import deepcopy
import unittest
from src.simulation.runner import Journal, summarize_attempts, start_attempt


class SimulationEvidenceContracts(unittest.TestCase):
    def test_changed_audit_record_is_rejected(self):
        j = Journal(); j.append('setup', None, 'a'); j.append('deal', 'a', 'b')
        Journal.validate(j.records)
        changed = deepcopy(j.records); changed[0]['details']['made_up_win'] = True
        with self.assertRaises(ValueError):
            Journal.validate(changed)

    def test_discontinuous_state_chain_is_rejected(self):
        j = Journal(); j.append('setup', None, 'a'); j.append('deal', 'other', 'b')
        with self.assertRaises(ValueError):
            Journal.validate(j.records)

    def test_incomplete_attempt_is_not_a_loss_draw_or_percentage(self):
        r = {'classification': 'unsupported_rule', 'completed': False, 'winner': None}
        summary = summarize_attempts([r, deepcopy(r)])
        self.assertEqual((summary['started_attempts'], summary['completed_games'], summary['draws']), (2, 0, 0))
        self.assertIsNone(summary['union_win_rate'])
        self.assertIsNone(summary['confederate_win_rate'])

    def test_outcome_on_incomplete_attempt_is_refused(self):
        with self.assertRaises(ValueError):
            summarize_attempts([{'classification': 'unsupported_rule', 'completed': False, 'winner': 'CSA'}])
        with self.assertRaises(ValueError):
            summarize_attempts([{'classification': 'completed_game', 'completed': True, 'winner': 'USA',
                                 'countable_complete_game': True, 'audit_status': 'unreviewed'}])

    def test_seeded_setup_attempt_is_replayable_and_remains_incomplete(self):
        a, b = start_attempt(1), start_attempt(1)
        self.assertEqual(a, b)
        self.assertFalse(a['completed'])
        self.assertEqual(a['normal_plays_completed'], 0)
        self.assertEqual(a['classification'], 'unsupported_rule')
        self.assertEqual(a['halt']['subsystem'], 'legal_candidate_generation')
        self.assertNotIn('draw_pile', a['next_policy_view'])
        self.assertNotIn('rng_state', a['next_policy_view'])
        self.assertNotIn('seed', a['next_policy_view'])
        self.assertEqual(a['final_private_replay_state']['deck']['hands']['USA'], [35, 66, 64, 58])
        Journal.validate(a['journal'])


if __name__ == '__main__':
    unittest.main()
