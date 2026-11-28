"""Source-rule response fixtures. These methods are not completed games."""
from dataclasses import replace
import random
import unittest

from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.turns import TurnDriver
from src.simulation.graph import MapGraph
from src.simulation.responses import (
    MoveWindow, ResponseNeed, response_options, choose_response, apply_response,
    begin_move, interception_candidates, attempt_interception,
    RetreatCandidate, RetreatChoices, resolve_retreat_choices, choose_retreat,
    attempt_prebattle_retreat, public_hash,
)


def fixture(actor='CSA', active=85, own=(), defender='USA'):
    s = new_1861_state(7)
    for side in ('USA', 'CSA'):
        for n in list(s.hands[side]):
            s.deck.draw_pile.append(n)
        s.hands[side].clear()
    for n in (active,) + tuple(own):
        s.deck.draw_pile.remove(n)
    s.hands[actor].append(active)
    s.hands[defender].extend(own)
    s.phase = 'strategy'; s.current_side = actor
    s.deck.reserve(actor, active, 'EC' if active in {83, 84, 85, 86, 87, 88, 99, 121} else 'OC')
    s.validate()
    return s, TurnDriver(s), MapGraph.load()


def window(actor='CSA', active=85, **kwargs):
    return MoveWindow('move-1', actor, kwargs.pop('window', 'activation'),
        kwargs.pop('movement_mode', 'land'), active,
        'EC' if active in {83, 84, 85, 86, 87, 88, 99, 121} else 'OC', **kwargs)


def die_state(s, value):
    for seed in range(1000):
        rng = random.Random(seed)
        saved = rng.getstate()
        if rng.randint(1, 6) == value:
            s.dice_rng_state = saved
            return
    raise AssertionError('Test die seed absent')


def put_cavalry(s, name='Stuart', side='CSA', location='Winchester, VA'):
    old = s.generals[name].get('space')
    if old: s.spaces[old].generals.remove(name)
    s.generals[name].update(status='map', space=location, revealed=True)
    s.spaces[location].generals.append(name)
    s.spaces[location].cavalry.append(name)
    s.cavalry[name] = {'side': side, 'space': location, 'general': name, 'sp': 1}
    s.spaces[location].infantry[side] -= 1


class ResponseWindowTests(unittest.TestCase):
    def test_empty_haversacks_actual_payment_preserves_normal_round(self):
        s, d, g = fixture(own=(1, 68))
        w = window()
        normal = dict(s.normal_round); current = s.current_side
        options = response_options(s.public_view('USA'), 'USA', w)
        self.assertEqual([o.card_number for o in options], [1])
        out = apply_response(d, 'USA', options[0], w)
        self.assertTrue(out.cancelled)
        self.assertEqual(s.hands['USA'], [68]); self.assertEqual(s.deck.discard, [1])
        self.assertEqual(s.normal_round, normal); self.assertEqual(s.current_side, current)
        self.assertEqual(s.deck.resolving[0]['card'], 85)
        self.assertEqual(s.deck.draws, 0)

    def test_cancel_land_not_unprinted_naval(self):
        s, _, _ = fixture(own=(1, 7))
        self.assertEqual(response_options(s.public_view('USA'), 'USA', window(movement_mode='naval')), ())
        w = window(window='before_expenditure', spent=1)
        self.assertEqual([o.card_number for o in response_options(s.public_view('USA'), 'USA', w)], [7])
        self.assertEqual(response_options(s.public_view('USA'), 'USA', replace(w, spent=2)), ())
        self.assertEqual(response_options(s.public_view('USA'), 'USA', replace(w, movement_mode='special_army_naval')), ())

    def test_quaker_and_guerrilla_only_real_strategy_two_or_three_general(self):
        s, _, _ = fixture(actor='USA', active=18, own=(89, 107), defender='CSA')
        w = window('USA', 18, commander='McDowell')
        self.assertEqual({o.card_number for o in response_options(s.public_view('CSA'), 'CSA', w)}, {89, 107})
        s.generals['Grant'].update(status='map', space='Cincinnati', revealed=True)
        s.spaces['Cincinnati'].generals.append('Grant')
        self.assertEqual(response_options(s.public_view('CSA'), 'CSA', replace(w, commander='Grant')), ())
        self.assertEqual(response_options(s.public_view('CSA'), 'CSA', replace(w, commander=None)), ())

    def test_storms_only_actual_three_oc_naval_and_removes(self):
        s, d, _ = fixture(actor='USA', active=17, own=(112,), defender='CSA')
        w = window('USA', 17, movement_mode='naval')
        self.assertEqual(response_options(s.public_view('CSA'), 'CSA', replace(w, activation_use='EC')), ())
        option = response_options(s.public_view('CSA'), 'CSA', w)[0]
        self.assertTrue(apply_response(d, 'CSA', option, w).cancelled)
        self.assertEqual(s.deck.removed, [112]); self.assertEqual(s.normal_round['CSA'], 0)

    def test_siege_actual_fort_required_replacement_once_and_no_free_round(self):
        s, d, _ = fixture(own=(130, 68))
        w = window(window='battle_start', destination='Manassas')
        self.assertEqual(response_options(s.public_view('USA'), 'USA', w), ())
        self.assertRaises(ValueError, response_options, s.public_view('USA'), 'USA', replace(w, confederate_fort=True))
        # Move one actual Confederate fort counter to the constructed battle.
        s.spaces['Dover, TN'].fort = None; s.spaces['Manassas'].fort = 'CSA'
        w = replace(w, confederate_fort=True)
        option = response_options(s.public_view('USA'), 'USA', w)[0]
        expected = s.deck.draw_pile[-1]
        out = apply_response(d, 'USA', option, w)
        self.assertTrue(out.battle_effects.suppress_enemy_fort)
        self.assertEqual(s.hands['USA'], [68, expected]); self.assertEqual(s.deck.draws, 1)
        self.assertEqual(s.deck.removed, [130]); self.assertEqual(s.normal_round['USA'], 0)
        before = s.canonical_hash()
        self.assertRaises(ValueError, apply_response, d, 'USA', option, w)
        self.assertEqual(s.canonical_hash(), before)

    def test_sigel_and_detached_cavalry_exact_battle_effects(self):
        s, _, _ = fixture(actor='USA', active=18, own=(28, 105), defender='CSA')
        put_cavalry(s, name='Stoneman', side='USA', location='Washington, DC')
        s.armies['Army of the Potomac']['cavalry'].append('Stoneman')
        enemy = {'kind': 'ARMY', 'side': 'USA', 'army': 'Army of the Potomac', 'cavalry': ('Stoneman',)}
        w = window('USA', 18, window='battle_start', destination='Manassas', attacker_formation=enemy)
        options = response_options(s.public_view('CSA'), 'CSA', w)
        effects = {o.card_number: o.effects for o in options}
        self.assertEqual(effects[28].extra_drm, 2)
        self.assertEqual(effects[105].enemy_commander_penalty, 2)
        self.assertTrue(effects[105].exclude_enemy_cavalry_ratings)
        self.assertTrue(effects[105].enemy_cavalry_casualty_immune)
        empty = replace(w, attacker_formation={**enemy, 'cavalry': ()})
        self.assertEqual([o.card_number for o in response_options(s.public_view('CSA'), 'CSA', empty)], [28])

    def test_public_policy_materiality_stale_and_secret_rejection(self):
        s, _, _ = fixture(own=(1, 7))
        view = s.public_view('USA'); w = window()
        need = ResponseNeed(public_hash(view), source='Actual public capital reach assessment')
        self.assertIsNone(choose_response(view, 'USA', w, {}, need))
        self.assertEqual(choose_response(view, 'USA', w, {}, replace(need, protects_capital=True)).card_number, 1)
        self.assertRaises(RulesBlocked, choose_response, view, 'USA', w, {}, None)
        changed = dict(view); changed['opponent_card_count'] += 1
        self.assertRaises(ValueError, choose_response, changed, 'USA', w, {}, need)
        private = dict(view); private['hands'] = {'CSA': [12]}
        self.assertRaises(ValueError, response_options, private, 'USA', w)
        self.assertRaises(ValueError, response_options, s.public_view('CSA'), 'USA', w)


class InterceptionAndRetreatTests(unittest.TestCase):
    def test_whole_force_not_soft_guard_and_one_actual_attempt(self):
        s, _, g = fixture(actor='USA', active=18, defender='CSA')
        s.spaces['Frederick'].infantry['USA'] += s.spaces['Harpers Ferry'].infantry['USA']; s.spaces['Harpers Ferry'].infantry['USA'] = 0
        s.spaces['Winchester, VA'].infantry['CSA'] = 4
        reaction = begin_move('m', 'USA')
        self.assertRaises(RulesBlocked, interception_candidates, s, g, 'CSA', 'Harpers Ferry', reaction_state=reaction)
        offers = interception_candidates(s, g, 'CSA', 'Harpers Ferry', reaction_state=reaction, connectivity_complete=True)
        johnston = next(o for o in offers if o.origin == 'Winchester, VA')
        self.assertEqual(johnston.formation['infantry'], 4)
        die_state(s, 6)
        # State-bound decisions are made AFTER seeded stream setup, before roll.
        offer = next(o for o in interception_candidates(s, g, 'CSA', 'Harpers Ferry', reaction_state=reaction, connectivity_complete=True) if o.origin == 'Winchester, VA')
        result = attempt_interception(s, offer, reaction)
        self.assertFalse(result.success); self.assertEqual(result.die, 6)
        self.assertTrue(reaction.ordinary_interception_used)
        self.assertEqual(interception_candidates(s, g, 'CSA', 'Harpers Ferry', reaction_state=reaction, connectivity_complete=True), ())
        self.assertFalse(begin_move('next-Campaign-move', 'USA').ordinary_interception_used)

    def test_fort_single_sp_moves_and_optional_one_not_two_garrison(self):
        s, _, g = fixture(actor='USA', active=18, defender='CSA')
        s.spaces['Frederick'].infantry['USA'] += s.spaces['Harpers Ferry'].infantry['USA']; s.spaces['Harpers Ferry'].infantry['USA'] = 0
        # Transfer an actual counter to Winchester and hold the exact fort total.
        s.spaces['Dover, TN'].fort = None; s.spaces['Winchester, VA'].fort = 'CSA'
        reaction = begin_move('m', 'USA')
        s.spaces['Winchester, VA'].infantry['CSA'] = 1
        offers = [o for o in interception_candidates(s, g, 'CSA', 'Harpers Ferry', reaction_state=reaction, connectivity_complete=True) if o.origin == 'Winchester, VA']
        self.assertEqual({o.formation['infantry'] for o in offers}, {1})
        s.spaces['Winchester, VA'].infantry['CSA'] = 4
        offers = [o for o in interception_candidates(s, g, 'CSA', 'Harpers Ferry', reaction_state=reaction, connectivity_complete=True) if o.origin == 'Winchester, VA']
        self.assertEqual({o.formation['infantry'] for o in offers}, {3, 4})

    def test_cavalry_minus_two_and_intercept_prevents_evasion(self):
        s, _, g = fixture(actor='USA', active=18, defender='CSA')
        s.spaces['Frederick'].infantry['USA'] += s.spaces['Harpers Ferry'].infantry['USA']; s.spaces['Harpers Ferry'].infantry['USA'] = 0
        put_cavalry(s)
        # A cavalry plus regular commander is a Corps, moves actual full payload.
        s.validate(); reaction = begin_move('m', 'USA'); die_state(s, 4)
        offer = next(o for o in interception_candidates(s, g, 'CSA', 'Harpers Ferry', reaction_state=reaction, connectivity_complete=True) if o.origin == 'Winchester, VA')
        self.assertEqual(offer.cavalry_modifier, -2)
        result = attempt_interception(s, offer, reaction)
        self.assertTrue(result.success); self.assertEqual(result.modified_die, 2)
        self.assertEqual(result.defender_drm, 2)
        choices = RetreatChoices('CSA', 'Winchester, VA', 'Harpers Ferry', s.canonical_hash(), ())
        self.assertRaises(ValueError, attempt_prebattle_retreat, s, offer.formation, choices, None, reaction)
        reaction.mark_lost_battle('Johnston', 8)
        reaction.battle_finished()
        self.assertFalse(reaction.successful_interception)
        self.assertTrue(reaction.ordinary_interception_used)
        self.assertTrue(reaction.has_automatic_retreat('Johnston', 8))

    def test_automatic_two_space_actual_payment_no_roll(self):
        s, d, g = fixture(actor='USA', active=18, own=(8,), defender='CSA')
        # Winchester-Strasburg-Staunton is a source road/rail path; actual
        # intermediate Confederate control is required by the card.
        reaction = begin_move('move-1', 'USA')
        offers = interception_candidates(s, g, 'CSA', 'Staunton', reaction_state=reaction, connectivity_complete=True, card_number=8)
        offer = next(o for o in offers if o.origin == 'Winchester, VA' and len(o.route) == 3)
        w = window('USA', 18, window='entry', destination='Staunton')
        option = response_options(s.public_view('CSA'), 'CSA', w)[0]
        before_rng = s.dice_rng_state
        self.assertRaises(RulesBlocked, apply_response, d, 'CSA', option, w)
        paid = apply_response(d, 'CSA', option, w, interception_offer=offer)
        result = attempt_interception(s, offer, reaction, automatic=True, paid_response=paid)
        self.assertTrue(result.success); self.assertIsNone(result.die); self.assertEqual(s.dice_rng_state, before_rng)
        self.assertEqual(s.deck.discard, [8]); self.assertEqual(s.normal_round['CSA'], 0)

    def test_automatic_path_enemy_intermediate_and_reused_attempt_block(self):
        s, _, g = fixture(actor='USA', active=18, own=(8,), defender='CSA')
        reaction = begin_move('m', 'USA')
        s.spaces['Strasburg'].pc = 'USA'
        offers = interception_candidates(s, g, 'CSA', 'Staunton', reaction_state=reaction, connectivity_complete=True, card_number=8)
        self.assertFalse(any(o.origin == 'Winchester, VA' and o.route[1] == 'Strasburg' for o in offers))
        reaction.ordinary_interception_used = True
        self.assertRaises(RulesBlocked, interception_candidates, s, g, 'CSA', 'Staunton', reaction_state=reaction, connectivity_complete=True, card_number=8)

    def test_before_battle_uses_separate_legal_set_not_forced_tiers(self):
        s, _, g = fixture(actor='USA', active=18, defender='CSA')
        s.spaces['Harpers Ferry'].infantry['USA'] = 0
        loc = lambda work, side, name: name == 'Strasburg'
        choices = resolve_retreat_choices(s, g, 'CSA', 'Winchester, VA', 'Harpers Ferry', loc=loc, before_battle=True, connectivity_complete=True)
        self.assertNotIn('Harpers Ferry', {c.destination for c in choices.candidates})
        self.assertTrue(all(c.priority == 1 and c.chooser == 'CSA' for c in choices.candidates))
        selected = choose_retreat(s.public_view('CSA'), choices, {'tie_direction': 'ascending'})
        self.assertEqual(selected.destination, 'Strasburg')

    def test_forced_retreat_highest_tier_and_legal_chooser(self):
        s, _, g = fixture(actor='USA', active=18, defender='CSA')
        choices = resolve_retreat_choices(s, g, 'CSA', 'Winchester, VA', 'Harpers Ferry', loc=lambda *a: True, connectivity_complete=True)
        self.assertTrue(choices.highest_priority())
        self.assertTrue(all(c.priority == 1 and c.chooser == 'CSA' for c in choices.highest_priority()))
        # Actual enemy-PC tier5 gives victory's choice to the Union.
        c1 = RetreatCandidate('Strasburg', None, priority=5, chooser='USA')
        c2 = RetreatCandidate('Culpepper', None, priority=5, chooser='USA')
        reviewed = RetreatChoices('CSA', 'Winchester, VA', 'Harpers Ferry', s.canonical_hash(), (c1, c2))
        self.assertRaises(ValueError, choose_retreat, s.public_view('CSA'), reviewed, {})
        chosen = choose_retreat(s.public_view('USA'), reviewed, {}, terminal_assessment=lambda c: (c.destination == 'Strasburg', False))
        self.assertEqual(chosen, c1)

    def test_unknown_retreat_loc_and_union_naval_alternatives_block(self):
        s, _, g = fixture(actor='USA', active=18, defender='CSA')
        self.assertRaises(RulesBlocked, resolve_retreat_choices, s, g, 'CSA', 'Winchester, VA', 'Harpers Ferry', loc=lambda *a: None, connectivity_complete=True)
        self.assertRaises(RulesBlocked, resolve_retreat_choices, s, g, 'USA', 'Washington, DC', 'Manassas', loc=lambda *a: True, connectivity_complete=True)

    def test_discretionary_retreat_failed_causes_battle_and_spends_no_intercept(self):
        s, _, _ = fixture(actor='USA', active=18, defender='CSA')
        reaction = begin_move('m', 'USA'); die_state(s, 6)
        dest = RetreatCandidate('Strasburg', None)
        choices = RetreatChoices('CSA', 'Winchester, VA', 'Harpers Ferry', s.canonical_hash(), (dest,))
        formation = {'kind': 'CORPS', 'side': 'CSA', 'commander': 'J. Johnston', 'infantry': 1, 'generals': ('J. Johnston',), 'cavalry': ()}
        result = attempt_prebattle_retreat(s, formation, choices, dest, reaction)
        self.assertFalse(result.success); self.assertTrue(result.battle_required)
        self.assertFalse(reaction.ordinary_interception_used); self.assertTrue(reaction.failed_prebattle_retreat)

    def test_cavalry_automatic_and_lost_army_permission_is_this_move_only(self):
        s, _, _ = fixture(actor='USA', active=18, defender='CSA')
        put_cavalry(s); s.spaces['Winchester, VA'].infantry['CSA'] = 0
        s.spaces['Winchester, VA'].generals.remove('J. Johnston'); s.generals['J. Johnston'].update(status='future', space=None, revealed=False)
        reaction = begin_move('m', 'USA')
        dest = RetreatCandidate('Strasburg', None)
        choices = RetreatChoices('CSA', 'Winchester, VA', 'Harpers Ferry', s.canonical_hash(), (dest,))
        f = {'kind': 'CAVALRY', 'side': 'CSA', 'commander': 'Stuart', 'infantry': 0, 'generals': ('Stuart',), 'cavalry': ('Stuart',)}
        rng = s.dice_rng_state
        result = attempt_prebattle_retreat(s, f, choices, dest, reaction)
        self.assertTrue(result.automatic); self.assertTrue(result.success); self.assertEqual(s.dice_rng_state, rng)
        self.assertFalse(reaction.ordinary_interception_used)
        reaction.mark_lost_battle('AOT', 5)
        self.assertTrue(reaction.has_automatic_retreat('AOT', 5))
        self.assertFalse(reaction.has_automatic_retreat('AOT', 8))
        self.assertFalse(begin_move('next', 'USA').has_automatic_retreat('AOT', 5))


if __name__ == '__main__':
    unittest.main()
