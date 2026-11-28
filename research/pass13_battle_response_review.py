"""Independent response/battle interoperability checks; no author-test imports."""
from pathlib import Path
from dataclasses import asdict
import hashlib
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.turns import TurnDriver
from src.simulation.responses import MoveWindow, response_options, apply_response
from src.simulation.battle import prepare_land_battle


def position():
    s = new_1861_state(812)
    for n, space in s.spaces.items():
        space.infantry = {'USA': 0, 'CSA': 0}
        space.generals = []; space.cavalry = []; space.army = None
    for g in s.generals.values():
        g.update(status='future', space=None, revealed=False)
    s.armies = {}; s.cavalry = {}
    s.phase = 'strategy'; s.current_side = 'USA'
    return s


def army(s, side, name, space, infantry, commander, subordinates=(), cavalry=()):
    s.spaces[space].infantry[side] = infantry
    s.spaces[space].pc = side
    generals = (commander,) + tuple(subordinates) + tuple(cavalry)
    for g in generals:
        s.generals[g].update(status='map', space=space, revealed=True)
    s.spaces[space].generals = list(generals)
    s.spaces[space].cavalry = list(cavalry)
    for c in cavalry:
        s.cavalry[c] = {'side': side, 'space': space, 'general': c, 'sp': 1}
    s.spaces[space].army = name
    s.armies[name] = {'side': side, 'space': space, 'commander': commander,
        'subordinates': list(subordinates) + list(cavalry), 'cavalry': list(cavalry), 'elite': 0}
    return {'kind': 'ARMY', 'side': side, 'space': space, 'army': name,
        'commander': commander, 'infantry': infantry, 'generals': generals, 'cavalry': tuple(cavalry)}


def ongoing(s, *, usa=(), csa=(), active=17):
    for n in (active,) + tuple(usa) + tuple(csa):
        s.deck.draw_pile.remove(n)
    s.hands['USA'] = [active] + list(usa); s.hands['CSA'] = list(csa)
    s.deck.reserve('USA', active, 'OC')
    s.validate()


def supply(s, **kw):
    # Explicit mechanical battle inputs. These do not certify complete LOC
    # topology or an entire military route to this constructed position.
    return {'battle_supply': {'USA': True, 'CSA': True},
        'supply_evidence': {side: {'position': s.canonical_hash(), 'source': 'declared independent constructed LOC'}
                            for side in ('USA', 'CSA')}, **kw}


class BattleResponseReview(unittest.TestCase):
    def test_actual_siege_response_suppresses_only_fort_and_replaces_once(self):
        s = position()
        a = army(s, 'USA', 'Army of the Potomac', 'Clarksville, TN', 10, 'Grant', ('Sherman',))
        # One actual Confederate infantry and counter fort, not an empty fort.
        s.spaces['Nashville'].infantry['CSA'] = 1; s.spaces['Nashville'].pc = 'CSA'
        s.spaces['Richmond'].fort = None; s.spaces['Nashville'].fort = 'CSA'
        ongoing(s, usa=(130,))
        base = prepare_land_battle(s, a, 'Clarksville, TN', 'Nashville', supply(s))
        self.assertEqual(base.drm['CSA']['parts']['fort'], 2)
        w = MoveWindow('siege-witness', 'USA', 'battle_start', 'land', 17, 'OC',
            commander='Grant', origin='Clarksville, TN', destination='Nashville', attacker_formation=a, confederate_fort=True)
        option = response_options(s.public_view('USA'), 'USA', w)[0]
        expected = s.deck.draw_pile[-1]
        paid = apply_response(TurnDriver(s), 'USA', option, w)
        p = prepare_land_battle(s, a, 'Clarksville, TN', 'Nashville', supply(s, responses=(paid.battle_effects,)))
        self.assertEqual(p.drm['CSA']['parts']['fort'], 0)
        self.assertTrue(p.inputs.defender_fort)
        self.assertEqual(len(p.forecast()['rolls']), 36)
        self.assertEqual(s.hands['USA'], [expected]); self.assertEqual(s.deck.removed, [130])
        self.assertEqual(s.deck.draws, 1); self.assertEqual(s.normal_round, {'USA': 0, 'CSA': 0})
        self.assertEqual(s.deck.resolving[0]['card'], 17)

    def test_real_sigel_payment_adds_exactly_two_to_confederate_battle_input(self):
        s = position()
        a = army(s, 'USA', 'Army of the Potomac', 'Clarksville, TN', 6, 'Grant', ('Sherman',))
        army(s, 'CSA', 'Army of Tennessee', 'Nashville', 5, 'J. Johnston', ('Longstreet',))
        ongoing(s, csa=(28,))
        base = prepare_land_battle(s, a, 'Clarksville, TN', 'Nashville', supply(s))
        w = MoveWindow('sigel-witness', 'USA', 'battle_start', 'land', 17, 'OC',
            commander='Grant', origin='Clarksville, TN', destination='Nashville', attacker_formation=a)
        paid = apply_response(TurnDriver(s), 'CSA', response_options(s.public_view('CSA'), 'CSA', w)[0], w)
        p = prepare_land_battle(s, a, 'Clarksville, TN', 'Nashville', supply(s, responses=(paid.battle_effects,)))
        self.assertEqual(p.inputs.defender_drm - base.inputs.defender_drm, 2)
        self.assertEqual(p.inputs.attacker_drm, base.inputs.attacker_drm)
        self.assertEqual(s.hands['CSA'], []); self.assertEqual(s.deck.discard, [28])

    def test_detached_cavalry_actual_army_reduces_commander_and_excludes_cavalry_only(self):
        s = position()
        a = army(s, 'USA', 'Army of the Potomac', 'Clarksville, TN', 6, 'Grant', ('Sherman',), ('Pleasonton',))
        army(s, 'CSA', 'Army of Tennessee', 'Nashville', 5, 'Lee', ('Longstreet',), ('Stuart',))
        ongoing(s, csa=(105,))
        w = MoveWindow('detached-witness', 'USA', 'battle_start', 'land', 17, 'OC',
            commander='Grant', origin='Clarksville, TN', destination='Nashville', attacker_formation=a)
        option = response_options(s.public_view('CSA'), 'CSA', w)[0]
        paid = apply_response(TurnDriver(s), 'CSA', option, w)
        p = prepare_land_battle(s, a, 'Clarksville, TN', 'Nashville', supply(s, responses=(paid.battle_effects,)))
        self.assertEqual(p.drm['USA']['parts']['commander'], 1)
        self.assertNotIn('Pleasonton', p.drm['USA']['subordinates'])
        self.assertIn('Sherman', p.drm['USA']['subordinates'])
        self.assertTrue(p.response_effects['USA']['casualty_cavalry_immune'])
        self.assertEqual(p.attacker['cavalry'], ('Pleasonton',))
        self.assertEqual(s.cavalry['Pleasonton']['sp'], 1)

    def test_detached_cavalry_below_zero_source_question_blocks_without_committing(self):
        s = position()
        a = army(s, 'USA', 'Army of the Potomac', 'Clarksville, TN', 6, 'McDowell', (), ('Pleasonton',))
        army(s, 'CSA', 'Army of Tennessee', 'Nashville', 5, 'Lee', ('Longstreet',), ('Stuart',))
        ongoing(s, csa=(105,))
        # This is an independent direct mechanical boundary. #105 does not
        # print a floor, unlike7.52; no primary source ruling was retrieved.
        before = s.canonical_hash()
        effect = {'side': 'CSA', 'card_number': 105, 'enemy_commander_penalty': 2,
            'exclude_enemy_cavalry_ratings': True, 'enemy_cavalry_casualty_immune': True}
        with self.assertRaises(RulesBlocked) as got:
            prepare_land_battle(s, a, 'Clarksville, TN', 'Nashville', supply(s, responses=(effect,)))
        self.assertEqual(got.exception.subsystem, 'card105_rating_floor')
        self.assertEqual(s.canonical_hash(), before)


def main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BattleResponseReview)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    paths = ['src/simulation/responses.py', 'src/simulation/battle.py',
             'research/pass13_battle_response_review.py', 'data/module_cards.json']
    report = {'scope': 'Independent source-grounded paid response/battle input contracts; no completed game',
        'tests_run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
        'passed': result.wasSuccessful(), 'full_games': 0,
        'source_question': {'card': 105, 'question': 'Does reducing an Army commander rating by2 allow negative ratings?',
            'status': 'No retrieved primary ruling; material below-zero branch now blocks',
            'before_observed': 'battle._rating silently clamped max(0,rating-commander_penalty)',
            'pre_fix_whole_file_sha256': None,
            'pre_fix_hash_note': 'Reviewer did not capture a whole-file digest before author corrected; no invented digest'},
        'hashes': {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}}
    out = ROOT / 'evidence/pass13/battle_response_review.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + '\n')
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
