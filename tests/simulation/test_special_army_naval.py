"""6.15 Army-size naval movement inside a Campaign (GMT 2024 rules)."""
import unittest

from src.simulation.campaign_live import play_campaign_land
from src.simulation.controller import initialize_dispatches
from src.simulation.graph import MapGraph
from src.simulation.naval_actions import prepare_special_army_naval_move
from src.simulation.services import RulesServices
from src.simulation.state import new_1861_state
from src.simulation.turns import TurnDriver

GRAPH = MapGraph.load()
CARD = 83   # Major Campaign


def fixture(commander='McClellan', space='Washington, DC'):
    s = new_1861_state(13001, 'campaign')
    if CARD in s.deck.draw_pile:
        s.deck.draw_pile.remove(CARD)
    s.hands['USA'].append(CARD)
    s.phase, s.current_side = 'strategy', 'USA'
    army = s.armies['Army of the Potomac']
    old = army['commander']
    if space != 'Washington, DC':
        w = s.spaces['Washington, DC']
        target = s.spaces[space]
        for g in list(w.generals):
            w.generals.remove(g)
            target.generals.append(g)
            s.generals[g]['space'] = space
        target.infantry['USA'], w.infantry['USA'] = w.infantry['USA'], 1
        target.pc = 'USA' if target.home_side != 'USA' else None
        w.army, target.army = None, 'Army of the Potomac'
        army['space'] = space
    s.generals[commander].update(status='map', space=space, revealed=True)
    s.spaces[space].generals.append(commander)
    army['commander'], army['subordinates'] = commander, [old]
    initialize_dispatches(s)
    s.validate()
    return s


def play(s, payload):
    svc = RulesServices(s, GRAPH, local_connectivity_complete=True)
    svc.enable_responses()
    calls = []

    def select(view, ledger):
        if calls:
            return {'stop': True, 'reason': 'done'}
        calls.append(1)
        return payload
    return play_campaign_land(TurnDriver(s), GRAPH, 'USA', CARD, select, svc.supply, crossing=svc.crossing,
                              response=svc.response_policy, battle=svc.battle,
                              context={'loc': svc.supply, 'after_battle': svc.response_policy.after_battle})


def reserved(s):
    work = s.clone()
    work.deck.reserve('USA', CARD, 'EC', kind='normal')
    return work


class SpecialArmyNavalTests(unittest.TestCase):
    def test_peninsula_move_takes_the_army_to_fort_monroe_and_uses_the_whole_campaign(self):
        s = fixture()
        carried = s.spaces['Washington, DC'].infantry['USA'] - 1
        r = play(s, {'movement_mode': 'special_army_naval', 'kind': 'ARMY', 'army': 'Army of the Potomac',
                     'destination': 'Fort Monroe', 'infantry': carried})
        ledger = r.details['campaign_ledger']
        self.assertTrue(ledger['special_army_naval'])
        self.assertEqual(ledger['slots_used'], ledger['maximum'])
        self.assertEqual(s.armies['Army of the Potomac']['space'], 'Fort Monroe')
        self.assertIn('McClellan', s.spaces['Fort Monroe'].generals)
        self.assertEqual(s.spaces['Washington, DC'].infantry['USA'], 1)

    def test_an_army_sails_with_at_most_fifteen_sp(self):
        s = fixture()
        s.spaces['Washington, DC'].infantry['USA'] = 20
        work = reserved(s)
        with self.assertRaises(ValueError):
            prepare_special_army_naval_move(work, GRAPH, CARD, 'Army of the Potomac', 'Fort Monroe')
        self.assertEqual(prepare_special_army_naval_move(work, GRAPH, CARD, 'Army of the Potomac',
                                                         'Fort Monroe', 15).infantry, 15)

    def test_peninsula_needs_one_of_the_three_commanders(self):
        s = fixture()
        work = reserved(s)
        work.armies['Army of the Potomac']['commander'] = 'McDowell'
        work.armies['Army of the Potomac']['subordinates'] = ['McClellan']
        with self.assertRaises(ValueError):
            prepare_special_army_naval_move(work, GRAPH, CARD, 'Army of the Potomac', 'Fort Monroe')

    def test_riverine_branch_is_grant_or_sherman_with_at_most_nine_sp(self):
        s = fixture('Grant', 'Cairo')
        work = reserved(s)
        work.spaces['Cairo'].infantry['USA'] = 9
        plan = prepare_special_army_naval_move(work, GRAPH, CARD, 'Army of the Potomac', 'Paducah')
        self.assertEqual((plan.branch, plan.infantry), ('riverine', 9))
        work.spaces['Cairo'].infantry['USA'] = 10
        with self.assertRaises(ValueError):
            prepare_special_army_naval_move(work, GRAPH, CARD, 'Army of the Potomac', 'Paducah')
        self.assertEqual(prepare_special_army_naval_move(work, GRAPH, CARD, 'Army of the Potomac',
                                                         'Paducah', 9).infantry, 9)
        mc = reserved(fixture('McClellan', 'Cairo'))
        with self.assertRaises(ValueError):
            prepare_special_army_naval_move(mc, GRAPH, CARD, 'Army of the Potomac', 'Paducah')

    def test_ordinary_naval_campaign_cannot_carry_an_army(self):
        s = fixture()
        with self.assertRaises(ValueError):
            play(s, {'movement_mode': 'naval', 'kind': 'ARMY', 'army': 'Army of the Potomac',
                     'origin': 'Washington, DC', 'destination': 'Fort Monroe', 'infantry': 3})


if __name__ == '__main__':
    unittest.main()
