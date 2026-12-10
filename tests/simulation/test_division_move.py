"""Controlled source-rule fixtures for the bounded Division kernel; no games."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from src.simulation.state import new_1861_state,RulesBlocked
from src.simulation.turns import TurnDriver
from src.simulation.graph import MapGraph
from src.simulation.division_move import prepare_division_move,play_prepared_division,UnopposedPassage


def fixture(side='USA',card=18):
    s=new_1861_state(9)
    # Explicit unopposed control position: no enemy general/Army can intercept;
    # enemy infantry garrisons remain. This is not a replay of earlier turns.
    enemy='CSA' if side=='USA' else 'USA'
    for name,g in s.generals.items():
        if g['side']==enemy and g.get('space'):
            space=s.spaces[g['space']];space.generals.remove(name);g.update(status='future',space=None,revealed=False)
    for name,army in list(s.armies.items()):
        if army['side']==enemy:s.spaces[army['space']].army=None;del s.armies[name]
    s.deck.draw_pile.remove(card);s.hands[side]=[card];s.phase='strategy';s.current_side=side
    s.validate();return s,TurnDriver(s),MapGraph.load()


def edge(g,a,b,*,mode=None,bar=None):
    choices=[e for e in g.edges if {e['a'],e['b']}=={a,b} and (mode is None or mode in e['modes'])]
    if bar is not None:choices=[e for e in choices if e['blue_bar_at_endpoints'].get(a)==bar]
    return choices[0]['source_record_id']


def quiet(s,p):
    # This implemented test provider proves globally no enemy interception
    # organization exists; no incomplete-graph absence inference is needed.
    enemy='CSA' if p.side=='USA' else 'USA'
    candidates=[n for n,x in s.spaces.items() if (x.infantry[enemy] or x.cavalry) and
                (x.army or any(s.generals[g]['side']==enemy for g in x.generals))]
    if candidates:raise RulesBlocked('Test provider does not handle a real enemy interceptor',subsystem='test_provider')
    return UnopposedPassage(s.canonical_hash(),p.route,p.edge_ids,(),(),('4.25','5.81'),
        'Actual enemy hand is empty and this controlled position has no enemy general, Army or cavalry anywhere')


class DivisionTests(unittest.TestCase):
    def test_cincinnati_falmouth_lexington_two_sp_no_pickup_and_army_join(self):
        s,d,g=fixture();s.spaces['Pittsburgh'].infantry['USA']-=2;s.spaces['Cincinnati'].infantry['USA']+=2
        s.spaces['Cairo'].infantry['USA']-=1;s.spaces['Falmouth'].infantry['USA']=1
        # Move the existing Army/commander as fixture setup, not an executor bonus.
        s.spaces['Washington, DC'].infantry['USA']=0;s.spaces['Washington, DC'].generals.remove('McDowell');s.spaces['Washington, DC'].army=None
        s.spaces['Lexington, KY'].infantry['USA']=5;s.spaces['Lexington, KY'].generals=['McDowell'];s.spaces['Lexington, KY'].army='Army of the Potomac'
        s.generals['McDowell']['space']='Lexington, KY';s.armies['Army of the Potomac']['space']='Lexington, KY'
        s.generals['Burnside'].update(status='map',space='Cincinnati',revealed=True);s.spaces['Cincinnati'].generals=['Burnside']
        for n in ('Falmouth','Lexington, KY'):s.spaces[n].pc='USA'
        s.validate();total=s.total_infantry('USA');pcs={n:x.pc for n,x in s.spaces.items()};sw={k:dict(v) for k,v in s.sw.items()}
        route=('Cincinnati','Falmouth','Lexington, KY');ids=(edge(g,*route[:2]),edge(g,*route[1:]))
        p=prepare_division_move(s,g,'USA',18,2,route,ids)
        receipt=play_prepared_division(d,g,p,quiet)
        self.assertEqual([s.spaces[n].infantry['USA'] for n in route],[1,1,7])
        self.assertEqual(s.spaces['Cincinnati'].generals,['Burnside'])
        self.assertEqual(s.spaces['Lexington, KY'].generals,['McDowell'])
        self.assertEqual(s.total_infantry('USA'),total);self.assertEqual({n:x.pc for n,x in s.spaces.items()},pcs);self.assertEqual(s.sw,sw)
        self.assertEqual(s.deck.discard,[18]);self.assertNotIn(18,s.deck.removed)
        self.assertEqual(s.normal_round['USA'],1);self.assertEqual(receipt.details['sp_picked_up'],0)

    def test_default_or_hidden_response_state_blocks_atomically(self):
        s,d,g=fixture(card=15);route=('Cincinnati','Falmouth');ids=(edge(g,*route),)
        p=prepare_division_move(s,g,'USA',15,1,route,ids);before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):play_prepared_division(d,g,p)
        self.assertEqual(s.canonical_hash(),before)
        s.deck.draw_pile.remove(89);s.hands['CSA'].append(89);s.validate();p=prepare_division_move(s,g,'USA',15,1,route,ids);before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):play_prepared_division(d,g,p,quiet)
        self.assertEqual(s.canonical_hash(),before)

    def test_oc_quantity_last_army_and_general_repair(self):
        s,d,g=fixture(card=15)
        with self.assertRaises(ValueError):prepare_division_move(s,g,'USA',15,2,('Cincinnati','Falmouth'),(edge(g,'Cincinnati','Falmouth'),))
        s.generals['Burnside'].update(status='map',space='Frederick',revealed=True);s.spaces['Frederick'].generals.append('Burnside')
        with self.assertRaises(RulesBlocked):prepare_division_move(s,g,'USA',15,1,('Frederick','Washington, DC'),(edge(g,'Frederick','Washington, DC'),))
        # Last ArmySP detach is legal only with its actual elimination effects.
        s.spaces['Washington, DC'].infantry['USA']=1
        with self.assertRaises(RulesBlocked) as err:prepare_division_move(s,g,'USA',15,1,('Washington, DC','Frederick'),(edge(g,'Washington, DC','Frederick'),))
        self.assertEqual(err.exception.subsystem,'army_elimination')

    def test_five_vs_seven_entire_friendly_rail_not_doubled(self):
        s,d,g=fixture(card=15)
        # Find a fully reviewed seven/eight-edge original-Union rail chain.
        allowed={'Illinois','Indiana','Ohio'}
        def search(path):
            if len(path)==9:return path
            for n,e in g.structural_neighbors(path[-1],mode='rail',turn=1):
                if n not in path and s.spaces[n].state in allowed:
                    r=search(path+[n])
                    if r:return r
        path=search(['Cincinnati']);self.assertIsNotNone(path)
        s.spaces[path[0]].infantry['USA']=1
        ids=tuple(edge(g,a,b,mode='rail') for a,b in zip(path,path[1:]))
        p=prepare_division_move(s,g,'USA',15,1,path[:8],ids[:7]);self.assertEqual(p.movement_allowance,7)
        with self.assertRaises(ValueError):prepare_division_move(s,g,'USA',15,1,path,ids)
        # Losing friendly control removes the whole two-space bonus.
        s.spaces[path[3]].pc='CSA'
        with self.assertRaises(ValueError):prepare_division_move(s,g,'USA',15,1,path[:8],ids[:7])

    def test_directional_bar_fort_entry_and_csa_control(self):
        s,d,g=fixture('CSA',15);s.spaces['Paducah'].infantry['CSA']=1;s.spaces['Paducah'].pc='CSA';s.spaces['Cairo'].infantry['USA']=0;s.spaces['Cairo'].pc='CSA'
        route=('Paducah','Cairo');eid=edge(g,*route,mode='road',bar=True);p=prepare_division_move(s,g,'CSA',15,1,route,(eid,))
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):play_prepared_division(d,g,p,quiet)
        self.assertEqual(s.canonical_hash(),before)
        with self.assertRaises(ValueError):play_prepared_division(d,g,p,quiet,naval_control=lambda w,n,e:True)
        self.assertEqual(s.canonical_hash(),before)
        play_prepared_division(d,g,p,quiet,naval_control=lambda w,n,e:False)
        self.assertEqual(s.spaces['Cairo'].infantry['CSA'],1)
        # Union can exit its own fortified Cairo over its bar; a fort only
        # blocks enemy river ENTRY, not that departure.
        s,d,g=fixture(card=15);s.spaces['Paducah'].pc='USA';s.spaces['Cairo'].fort='USA';s.available_forts['USA']-=1
        p=prepare_division_move(s,g,'USA',15,1,('Cairo','Paducah'),(edge(g,'Cairo','Paducah',mode='road',bar=True),))
        play_prepared_division(d,g,p,quiet);self.assertEqual(s.spaces['Paducah'].infantry['USA'],1)

    def test_dover_west_bar_uses_tennessee_not_overall_cumberland_control(self):
        s,d,g=fixture('CSA',15)
        #6.26B: Paducahfort denies west Tennessee crossing while Dover remains
        #under Union naval control from the Cumberland. Remove Doverfort.
        s.spaces['Dover, TN'].fort=None;s.available_forts['CSA']+=1
        s.spaces['Paducah'].fort='CSA';s.spaces['Paducah'].pc='CSA';s.available_forts['CSA']-=1
        s.spaces['Columbus, KY'].infantry['CSA']-=1;s.spaces['McKenzie'].infantry['CSA']=1
        route=('McKenzie','Dover, TN');eid=edge(g,*route,mode='rail')
        p=prepare_division_move(s,g,'CSA',15,1,route,(eid,))
        overall_port_control={'Dover, TN':True};seen=[]
        def crossed_bar_control(w,n,e):
            self.assertTrue(overall_port_control[n])
            self.assertEqual((e['movement_from'],e['movement_to'],e['crossed_endpoint'],e['crossing_direction']),
                             ('McKenzie','Dover, TN','Dover, TN','entry'))
            self.assertEqual(e['source_record_id'],eid);seen.append(n)
            return False # Actual west-Tennessee blue bar, not overall port.
        total=s.total_infantry('CSA');play_prepared_division(d,g,p,quiet,naval_control=crossed_bar_control)
        self.assertEqual(seen,['Dover, TN']);self.assertEqual(s.spaces['Dover, TN'].infantry['CSA'],2)
        self.assertEqual(s.total_infantry('CSA'),total)

    def test_enemy_neutral_state_entry_and_combat_are_not_simplified(self):
        s,d,g=fixture(card=15);s.spaces['Falmouth'].pc='CSA'
        with self.assertRaises(ValueError):prepare_division_move(s,g,'USA',15,1,('Cincinnati','Falmouth'),(edge(g,'Cincinnati','Falmouth'),))
        s.spaces['Falmouth'].pc=None;s.spaces['Falmouth'].infantry['CSA']=1
        with self.assertRaises(RulesBlocked):prepare_division_move(s,g,'USA',15,1,('Cincinnati','Falmouth'),(edge(g,'Cincinnati','Falmouth'),))

    def test_stale_graph_edge_and_provider_mutation_are_atomic(self):
        s,d,g=fixture(card=15);route=('Cincinnati','Falmouth');eid=edge(g,*route);p=prepare_division_move(s,g,'USA',15,1,route,(eid,));before=s.canonical_hash()
        def bad(w,p):w.blockade=1;return quiet(w,p)
        with self.assertRaises(RulesBlocked):play_prepared_division(d,g,p,bad)
        self.assertEqual(s.canonical_hash(),before)
        g.edges[0]['reviewed']=False
        g.refresh_content_hash()   # a loaded map is immutable; a deliberate edit re-hashes it
        with self.assertRaises(RulesBlocked):play_prepared_division(d,g,p,quiet)
        self.assertEqual(s.canonical_hash(),before)

    def test_no_invented_fifteen_sp_space_cap(self):
        s,d,g=fixture(card=15);s.spaces['Washington, DC'].infantry['USA']=15
        p=prepare_division_move(s,g,'USA',15,1,('Frederick','Washington, DC'),(edge(g,'Frederick','Washington, DC'),))
        total=s.total_infantry('USA');play_prepared_division(d,g,p,quiet)
        self.assertEqual(s.spaces['Washington, DC'].infantry['USA'],16);self.assertEqual(s.total_infantry('USA'),total)

    def test_date_and_special_route_permissions(self):
        s,d,g=fixture(card=15);s.spaces['Danville'].infantry['USA']=1
        for n in ('Danville','Greensboro'):s.spaces[n].pc='USA'
        eid=edge(g,'Danville','Greensboro',mode='rail')
        with self.assertRaises(ValueError):prepare_division_move(s,g,'USA',15,1,('Danville','Greensboro'),(eid,),modes=('rail',))
        road=edge(g,'Danville','Greensboro',mode='road');p=prepare_division_move(s,g,'USA',15,1,('Danville','Greensboro'),(road,),modes=('road',));self.assertEqual(p.modes,('road',))
        s.turn=10;p=prepare_division_move(s,g,'USA',15,1,('Danville','Greensboro'),(eid,),modes=('rail',));self.assertEqual(p.modes,('rail',))
        with self.assertRaises((ValueError,RulesBlocked)):prepare_division_move(s,g,'USA',15,1,('Grafton','Harpers Ferry'),(edge(g,'Grafton','Harpers Ferry'),))
        s.spaces['Jacksonville, AL'].infantry['USA']=1
        with self.assertRaises((ValueError,RulesBlocked)):prepare_division_move(s,g,'USA',15,1,('Jacksonville, AL','Decatur, AL'),(edge(g,'Jacksonville, AL','Decatur, AL'),))

if __name__=='__main__':unittest.main(verbosity=2)
