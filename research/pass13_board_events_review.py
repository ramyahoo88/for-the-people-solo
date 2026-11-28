"""Independent, bounded source-contract review of board_events.py.

Run --strict-source to additionally reopen the original immutable module map.
Neither mode runs a game or asserts whole-engine coverage.
"""
from pathlib import Path
import argparse
from dataclasses import replace
from hashlib import sha256
from io import BytesIO, StringIO
import json
import random
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.simulation.board_events import (BoardEventContext, PRO_UNION_SPACES,
    prepare_board_event, play_prepared_board_event, play_board_event)
from src.simulation.graph import MapGraph
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.supply import SupplyResolver
from src.simulation.turns import TurnDriver
from src.simulation.battle import apply_force_loss

G = MapGraph.load()
STRICT = False
ORIGINAL = ROOT.parent / 'upload/For_the_People_3.5.vmod.zip'
EXPECTED_UNIONIST = {'Clinton','Cleveland, TN','Knoxville','Rodgersville',
                     'Morgantown','Greenville, SC','Spartanburg','Alston'}


def position(card, actor='USA', enemy_hand=(), *, scenario='1861'):
    s = new_1861_state(21407, scenario)
    for name, node in G.nodes.items():
        s.spaces[name].resource_value = node['properties']['resource_value']
    enemy = 'CSA' if actor == 'USA' else 'USA'
    for n in (card, *enemy_hand):
        s.deck.draw_pile.remove(n)
    s.deck.hands[actor] = [card]
    s.deck.hands[enemy] = list(enemy_hand)
    s.phase, s.current_side = 'strategy', actor
    s.validate()
    return s


def loc(s, side, name):
    return SupplyResolver(s, G).loc(side, name)


CTX = BoardEventContext(graph=G, loc=loc)


class IndependentBoardContracts(unittest.TestCase):
    def unchanged_rejection(self, state, action, exception=ValueError):
        before = state.to_dict()
        with self.assertRaises(exception):
            action()
        self.assertEqual(state.to_dict(), before)

    def test_copperheads_cannot_displace_relocated_union_national_capital(self):
        s = position(2, 'CSA')
        s.capitals['USA'] = 'Sidney'
        self.unchanged_rejection(s, lambda: play_board_event(TurnDriver(s),'CSA',2,
            {'branch':'pc','targets':['Sidney','Dayton']}, CTX))

    def test_lyon_cannot_destroy_unoccupied_confederate_fort(self):
        s = position(11)
        s.spaces['St. Joseph'].fort = 'CSA'
        s.available_forts['CSA'] -= 1
        s.validate()
        self.unchanged_rejection(s, lambda: play_board_event(TurnDriver(s),'USA',11,
            {'targets':['St. Joseph','Lexington, MO','Jefferson City']}, CTX))

    def test_crittenden_excludes_destroyed_resources_as_printed_resource_spaces(self):
        s = position(29)
        s.spaces['Fayetteville, NC'].resource_destroyed = True
        self.unchanged_rejection(s, lambda: play_board_event(TurnDriver(s),'USA',29,
            {'targets':['Fayetteville, NC','Lexington, MO']}, CTX))

    def test_crittenden_can_flip_border_but_not_other_enemy_pc(self):
        s = position(29)
        s.spaces['Lexington, MO'].pc = 'CSA'
        play_board_event(TurnDriver(s),'USA',29,
            {'targets':['Lexington, MO','Jefferson City']}, CTX)
        self.assertEqual(s.control_of('Lexington, MO'), 'USA')
        bad = position(29)
        bad.spaces['Humboldt'].pc = 'CSA'
        self.unchanged_rejection(bad, lambda: play_board_event(TurnDriver(bad),'USA',29,
            {'targets':['Humboldt','Jefferson City']}, CTX))

    def test_cotton_places_in_two_closed_ports_without_open_port_substitution(self):
        s = position(26, 'CSA')
        ctx = replace(CTX, port_open=lambda *_: False)
        play_board_event(TurnDriver(s),'CSA',26,{'placements':['Norfolk','Savannah']},ctx)
        self.assertEqual(s.spaces['Norfolk'].infantry['CSA'],1)
        self.assertEqual(s.spaces['Savannah'].infantry['CSA'],1)
        self.assertIn(26,s.deck.removed)

    def test_port_event_cannot_lose_sp_when_three_actual_ports_available(self):
        s = position(106,'CSA')
        ctx = replace(CTX, port_open=lambda w,n:n in {'Norfolk','Savannah','Mobile'})
        self.unchanged_rejection(s, lambda: play_board_event(TurnDriver(s),'CSA',106,
            {'placements':['Norfolk','Savannah']},ctx))

    def test_actual_face_46_requires_two_tennessee_unionist_targets(self):
        s=position(46)
        play_board_event(TurnDriver(s),'USA',46,{'targets':['Clinton','Knoxville']},CTX)
        self.assertEqual(s.control_of('Clinton'),'USA')
        self.assertEqual(s.control_of('Knoxville'),'USA')
        bad=position(46)
        self.unchanged_rejection(bad,lambda:play_board_event(TurnDriver(bad),'USA',46,
            {'targets':['Clinton','Alston']},CTX))

    def test_global_unionist_reinforcement_ban_covers_eastern_inventory(self):
        self.assertEqual(set(PRO_UNION_SPACES),EXPECTED_UNIONIST)
        s=position(22,'CSA')
        self.unchanged_rejection(s,lambda:play_board_event(TurnDriver(s),'CSA',22,
            {'placements':['Alston','Richmond','Little Rock']},CTX))
        allowed=position(80,'CSA')
        play_board_event(TurnDriver(allowed),'CSA',80,{'placements':['Alston']*3},CTX)
        self.assertEqual(allowed.spaces['Alston'].infantry['CSA'],3)
        self.assertEqual(allowed.sw['CSA'],{'value':94,'direction':'-'})

    def test_barton_cannot_split_less_than_fixed_three_infantry(self):
        s=position(9)
        self.unchanged_rejection(s,lambda:play_board_event(TurnDriver(s),'USA',9,
            {'placements':['Washington, DC','Cincinnati']},CTX))

    def test_normal_loss_choice_is_bound_once_before_payment(self):
        s=position(65,'CSA',enemy_hand=(64,))
        seen=[]
        def choose(view,number,affected,count):
            self.assertEqual((number,affected,count),(65,'USA',3))
            self.assertEqual(view['own_hand'],[64])
            self.assertNotIn('hands',view)
            self.assertNotIn('dice_rng_state',view)
            seen.append(view)
            return ['Washington, DC']*3
        ctx=replace(CTX,loss_selector=choose)
        plan=prepare_board_event(s,'CSA',65,{},ctx)
        self.assertEqual(len(seen),1)
        play_prepared_board_event(TurnDriver(s),plan,ctx)
        self.assertEqual(len(seen),1)

    def test_random_discard_uses_actual_uniform_rng_index_after_payment(self):
        s=position(25,enemy_hand=(64,65,66,67))
        rng=random.Random();rng.setstate(s.dice_rng_state)
        expected_index=rng.randrange(4)
        expected=s.hands['CSA'][expected_index]
        before_rng=s.dice_rng_state
        plan=prepare_board_event(s,'USA',25,{},CTX)
        self.assertEqual(before_rng,s.dice_rng_state)
        receipt=play_prepared_board_event(TurnDriver(s),plan,CTX)
        self.assertEqual(receipt.details['random_hand_discard']['card'],expected)
        self.assertEqual(receipt.details['random_hand_discard']['random_index'],expected_index)
        self.assertEqual(s.dice_rng_state,rng.getstate())

    def test_random_triggered_ep_selects_losses_only_after_the_real_draw(self):
        s=position(25,enemy_hand=(81,))
        s.ep_qualified_while_held=True
        calls=[]
        def choose(view,number,affected,count):
            self.assertEqual((number,affected,count),(81,'CSA',3))
            self.assertEqual(view['own_hand'],[])
            self.assertNotIn('dice_rng_state',view)
            calls.append(view)
            return ['Richmond','Mobile','Little Rock']
        ctx=replace(CTX,loss_selector=choose)
        plan=prepare_board_event(s,'USA',25,{},ctx)
        self.assertEqual(calls,[])
        play_prepared_board_event(TurnDriver(s),plan,ctx)
        self.assertEqual(len(calls),1)
        self.assertEqual(s.normal_round,{'USA':1,'CSA':0})
        self.assertIn(81,s.deck.removed)

    def test_random_triggered_foreign_intervention_has_no_free_current_arrivals(self):
        s=position(25,enemy_hand=(82,))
        s.sw['CSA']['value']=110
        before=s.total_infantry('USA')
        play_board_event(TurnDriver(s),'USA',25,{},CTX)
        self.assertTrue(s.foreign_intervention)
        self.assertEqual(s.total_infantry('USA'),before)
        self.assertEqual(s.sw['USA'],{'value':90,'direction':'-'})
        self.assertEqual(s.normal_round,{'USA':1,'CSA':0})

    def test_actual_loss_helper_eliminates_army_and_returns_real_general(self):
        s=position(65,'CSA')
        s.spaces['Washington, DC'].infantry['USA']=1
        ctx=replace(CTX,infantry_loss=apply_force_loss)
        play_board_event(TurnDriver(s),'CSA',65,
            {'losses':['Washington, DC','Cincinnati','Columbus, OH'],'loss_selector_side':'USA'},ctx)
        self.assertNotIn('Army of the Potomac',s.armies)
        self.assertEqual(s.sw['USA'],{'value':90,'direction':'-'})
        self.assertEqual(s.generals['McDowell']['space'],None)
        self.assertEqual(s.generals['McDowell']['return_turn'],2)
        self.assertEqual(s.spaces['Washington, DC'].fort,'USA')

    def test_loss_without_consequence_service_stops_atomically(self):
        s=position(65,'CSA')
        s.spaces['Washington, DC'].infantry['USA']=1
        self.unchanged_rejection(s,lambda:play_board_event(TurnDriver(s),'CSA',65,
            {'losses':['Washington, DC','Cincinnati','Columbus, OH'],'loss_selector_side':'USA'},CTX),RulesBlocked)

    def test_washington_defenses_fort_quantities_are_official_maxima(self):
        #Official Q&A8/2004 explicitly names this card and permits fewer forts.
        for branch,target in (('any_two','Cincinnati'),('capital_three','Frederick')):
            with self.subTest(branch=branch):
                s=position(113)
                play_board_event(TurnDriver(s),'USA',113,{'branch':branch,'targets':[target]},CTX)
                self.assertEqual(s.spaces[target].fort,'USA')
                self.assertEqual(s.available_forts['USA'],10)


class OriginalMapSourceReview(unittest.TestCase):
    def test_original_map_and_all_original_confederate_node_bottoms(self):
        from PIL import Image
        self.assertEqual(sha256(ORIGINAL.read_bytes()).hexdigest(),
            'a0ce1251e7858f48f68e2274ddb1a508a2557f77540681946d64e21fc3455224')
        with zipfile.ZipFile(ORIGINAL) as z:
            raw=z.read('images/FTP map-2014C BR.png')
        self.assertEqual(sha256(raw).hexdigest(),
            'be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99')
        image=Image.open(BytesIO(raw)).convert('RGB')
        found=set()
        inspected=0
        for name,node in G.nodes.items():
            if node['state'] not in {'Virginia','North Carolina','South Carolina','Georgia','Florida',
                    'Tennessee','Alabama','Mississippi','Arkansas','Louisiana','Texas'}:
                continue
            if node['properties']['coastal_fort']:
                continue
            #A 5x5 center patch lies inside each ordinary space's bottom field,
            #clear of its edge, title and the state/code at the top.
            original_node=G.expected[name]
            x,y=original_node['x'],original_node['y']+35
            pixels=[image.getpixel((x+dx,y+dy)) for dx in range(-2,3) for dy in range(-2,3)]
            blue=sum(b>150 and g>140 and r<150 and b-r>35 for r,g,b in pixels)
            if blue>=20:found.add(name)
            inspected+=1
        self.assertGreater(inspected,100)
        self.assertEqual(found,EXPECTED_UNIONIST)


def main():
    global STRICT,ORIGINAL
    parser=argparse.ArgumentParser()
    parser.add_argument('--strict-source',action='store_true')
    parser.add_argument('--original',type=Path,default=ORIGINAL)
    args=parser.parse_args()
    STRICT,ORIGINAL=args.strict_source,args.original
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(IndependentBoardContracts)
    if STRICT:
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(OriginalMapSourceReview))
    stream=StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    paths=['src/simulation/board_events.py','src/simulation/state.py','src/simulation/battle.py',
           'src/simulation/turns.py','src/simulation/supply.py',
           'research/pass13_board_events_review.py']
    receipt={'scope':'Independent bounded board-event contracts; no completed games',
             'strict_original_map_source':STRICT,'tests':result.testsRun,
             'failures':len(result.failures),'errors':len(result.errors),'skips':len(result.skipped),
             'passed':result.wasSuccessful(),'completed_games':0,
             'source_hashes':{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}}
    suffix='_strict' if STRICT else ''
    folder=ROOT/'evidence/pass13'
    folder.mkdir(parents=True,exist_ok=True)
    (folder/f'board_events_review{suffix}.json').write_text(json.dumps(receipt,indent=2)+'\n')
    (folder/f'board_events_review{suffix}_output.txt').write_text(stream.getvalue())
    print(stream.getvalue())
    print(json.dumps(receipt,indent=2))
    return 0 if result.wasSuccessful() else 1


if __name__=='__main__':
    raise SystemExit(main())
