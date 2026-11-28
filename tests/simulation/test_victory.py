import unittest
from src.simulation.victory import score_1861, campaign_checkpoint, campaign_final, ScoringAmbiguity


class OfficialVictoryBoundaries(unittest.TestCase):
    neutral = {'Missouri': None, 'Kentucky': None, 'West Virginia': None}

    def test_1861_exact_sw_thresholds_are_strict(self):
        self.assertEqual(score_1861(self.neutral, 85, 80).result, 'draw')
        self.assertEqual(score_1861(self.neutral, 85, 79).winner, 'USA')
        self.assertEqual(score_1861(self.neutral, 84, 80).winner, 'CSA')

    def test_1861_union_needs_all_three_states_csa_needs_two(self):
        c = dict(self.neutral, Missouri='USA', Kentucky='USA')
        self.assertEqual(score_1861(c, 100, 100).result, 'draw')
        c['West Virginia'] = 'USA'
        self.assertEqual(score_1861(c, 100, 100).winner, 'USA')
        c.update(Missouri='CSA', Kentucky='CSA', **{'West Virginia': 'USA'})
        self.assertEqual(score_1861(c, 100, 100).winner, 'CSA')

    def test_simultaneous_scenario_conditions_block_instead_of_fake_draw(self):
        with self.assertRaises(ScoringAmbiguity):
            score_1861(self.neutral, 84, 79)
        with self.assertRaises(ScoringAmbiguity):
            score_1861(dict(self.neutral, Missouri='CSA', Kentucky='CSA'), 100, 79)

    def test_simultaneous_campaign_zero_goes_union(self):
        self.assertEqual(campaign_checkpoint(0, 0, turn=2, checkpoint='pc_step').winner, 'USA')

    def test_two_to_one_requires_strictly_greater_at_actual_turn_end(self):
        self.assertEqual(campaign_checkpoint(50, 100, turn=3, checkpoint='turn_end').result, 'ongoing')
        self.assertEqual(campaign_checkpoint(50, 101, turn=3, checkpoint='instant').result, 'ongoing')
        self.assertEqual(campaign_checkpoint(50, 101, turn=3, checkpoint='turn_end').winner, 'CSA')

    def test_fall1864_election_threshold_timing(self):
        self.assertEqual(campaign_checkpoint(49, 90, turn=12, checkpoint='instant').result, 'ongoing')
        self.assertEqual(campaign_checkpoint(49, 90, turn=11, checkpoint='turn_end').result, 'ongoing')
        self.assertEqual(campaign_checkpoint(50, 90, turn=12, checkpoint='turn_end').result, 'ongoing')
        self.assertEqual(campaign_checkpoint(49, 90, turn=12, checkpoint='turn_end').winner, 'CSA')

    def test_resources_and_ports_both_required_and_unknown_is_not_true(self):
        for resources, ports in [(True, False), (False, True), (True, None), (None, True)]:
            self.assertEqual(campaign_checkpoint(100, 100, turn=4, checkpoint='instant',
                             all_resources_destroyed=resources, all_blockade_ports_closed=ports).result, 'ongoing')
        self.assertEqual(campaign_checkpoint(100, 100, turn=4, checkpoint='instant',
                         all_resources_destroyed=True, all_blockade_ports_closed=True).winner, 'USA')

    def test_final_scoring_states_cancellations_and_full25point_steps(self):
        self.assertEqual(campaign_final(controlled_states=9, cancelled_states=0, union_sw=74, confederate_sw=50).winner, 'CSA')
        self.assertEqual(campaign_final(controlled_states=9, cancelled_states=0, union_sw=75, confederate_sw=50).winner, 'USA')
        self.assertEqual(campaign_final(controlled_states=10, cancelled_states=1, union_sw=50, confederate_sw=50).winner, 'CSA')
        self.assertEqual(campaign_final(controlled_states=10, cancelled_states=1, union_sw=75, confederate_sw=50).winner, 'USA')
        self.assertEqual(campaign_final(controlled_states=10, cancelled_states=0, union_sw=25, confederate_sw=50).winner, 'USA')


if __name__ == '__main__':
    unittest.main()
