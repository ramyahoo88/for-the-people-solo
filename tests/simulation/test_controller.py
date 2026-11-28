from copy import deepcopy
import json
import unittest
from src.simulation.state import WorldState, new_1861_state
from src.simulation.turns import TurnDriver
from src.simulation.controller import initialize_dispatches, prepare_normal_dispatch, policy_view


class RealDispatchLifecycle(unittest.TestCase):
    def start(self):
        state = new_1861_state(1)
        initialize_dispatches(state)
        driver = TurnDriver(state); driver.deal(); driver.choose_first('USA')
        return state

    def test_setup_face_then_new_normal_face_without_any_strategy_draw(self):
        s = self.start()
        old = s.dispatch_state['USA']['deck']['current']
        cards = deepcopy(s.deck.to_dict())
        current = prepare_normal_dispatch(s)
        self.assertNotEqual(current, old)
        self.assertEqual(s.dispatch_state['USA']['deck']['discard'], [old])
        self.assertEqual(s.deck.to_dict(), cards)
        self.assertEqual(s.strategy_round, 0)

    def test_reentering_same_pending_round_does_not_reveal_twice(self):
        s = self.start(); current = prepare_normal_dispatch(s)
        # Both accepted in-memory token forms must preserve the same round.
        s.dispatch_state['USA']['prepared_normal_round'] = tuple(s.dispatch_state['USA']['prepared_normal_round'])
        before = s.canonical_hash()
        self.assertEqual(prepare_normal_dispatch(s), current)
        self.assertEqual(s.canonical_hash(), before)

    def test_private_roundtrip_keeps_deck_and_public_view_hides_future(self):
        s = self.start(); prepare_normal_dispatch(s)
        saved = WorldState.from_dict(json.loads(json.dumps(s.to_dict())))
        self.assertEqual(policy_view(s, 'USA'), policy_view(saved, 'USA'))
        view = policy_view(saved, 'USA')
        self.assertIn('face_up_dispatch', view)
        for secret in ('draw_pile', 'rng_state', 'dispatch_state', 'dice_rng_state', 'seed'):
            self.assertNotIn(secret, view)
        before = saved.canonical_hash(); prepare_normal_dispatch(saved)
        self.assertEqual(saved.canonical_hash(), before)

    def test_no_dispatch_reinitialization_or_reveal_during_response(self):
        s = self.start()
        with self.assertRaises(ValueError): initialize_dispatches(s)
        s.deck.reserve('USA', s.hands['USA'][0], 'OC')
        with self.assertRaises(ValueError): prepare_normal_dispatch(s)

    def test_duplicate_private_deck_ids_block_even_prepared_round_and_view(self):
        s = self.start(); prepare_normal_dispatch(s)
        raw = s.dispatch_state['USA']['deck']
        raw['draw_pile'][-1] = raw['draw_pile'][0]
        for operation in (lambda: prepare_normal_dispatch(s), lambda: policy_view(s, 'USA')):
            with self.assertRaises(ValueError): operation()

    def test_wrong_side_current_face_and_future_prepared_token_block(self):
        for mutate in (lambda r: r['deck'].__setitem__('side', 'CSA'),
                       lambda r: r['deck'].__setitem__('current', 'CSA-01'),
                       lambda r: r.__setitem__('prepared_normal_round', [2, 1])):
            s = self.start(); mutate(s.dispatch_state['USA'])
            with self.assertRaises(ValueError): policy_view(s, 'USA')


if __name__ == '__main__': unittest.main()
