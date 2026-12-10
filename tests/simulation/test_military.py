"""Source-derived land operation contracts; constructed positions, not games."""
import unittest
from copy import deepcopy
import random

from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.turns import TurnDriver
from src.simulation.graph import MapGraph
from src.simulation.runner import attach_known_map_properties
from src.simulation.military import (relocate_formation, 
    MilitaryStep, prepare_military_move, play_prepared_military_move, prepare_event_corps_move,
    play_create_army, play_build_fort, prepare_campaign_military_move,
    execute_prepared_military_activation,
)


GRAPH=MapGraph.load()


def position(side='USA', card=9):
    """Isolate a physical unit fixture while conserving every real card/fort."""
    s=new_1861_state(113)
    attach_known_map_properties(s,GRAPH)
    for space in s.spaces.values():
        space.infantry={'USA':0,'CSA':0}
        space.generals=[];space.army=None;space.cavalry=[];space.fort=None
    s.armies={};s.cavalry={};s.available_forts={'USA':12,'CSA':6}
    for g in s.generals.values():
        g.update(status='future',space=None,arrival_turn=None,revealed=False)
    s.phase='strategy';s.current_side=side
    s.deck.draw_pile.remove(card);s.hands[side].append(card)
    s.validate()
    return s


def general(s,name,space):
    s.generals[name].update(status='map',space=space,revealed=True)
    s.spaces[space].generals.append(name)


def army(s,name,space,commander,infantry,companions=()):
    general(s,commander,space)
    for g in companions:general(s,g,space)
    s.spaces[space].infantry[s.generals[commander]['side']]=infantry
    s.spaces[space].army=name
    s.armies[name]={'side':s.generals[commander]['side'],'space':space,'commander':commander,
                    'subordinates':list(companions),'cavalry':[],'elite':0}


def cavalry(s,name,space):
    general(s,name,space)
    side=s.generals[name]['side']
    s.spaces[space].cavalry.append(name)
    s.cavalry[name]={'side':side,'space':space,'general':name,'sp':1}


def move(a,b,mode=None):
    e=next(e for e in GRAPH.edges if {e['a'],e['b']}=={a,b} and
           (mode is None or mode in e['modes']))
    mode=mode or ('rail' if 'rail'in e['modes'] else 'road')
    return MilitaryStep('move',b,e['source_record_id'],mode)


def isolated_passage(s,f,a,b,e,context):
    """Fixture oracle: no defender hand or force exists anywhere in these cases."""
    enemy='CSA' if f['side']=='USA' else 'USA'
    if s.hands[enemy] or any(t.infantry[enemy] or any(s.cavalry[c]['side']==enemy for c in t.cavalry)
                              for t in s.spaces.values()):
        raise RulesBlocked('Fixture is not the declared empty-enemy position',subsystem='fixture')
    return {'implemented':True,'source_sections':('4.25','5.81','7.2'),
            'reason':'Actual constructed fixture has no opposing card or field force'}


class MilitaryContracts(unittest.TestCase):
    def test_real_mcdowell_army_move_keeps_identity_and_real_payment(self):
        s=position();army(s,'Army of the Potomac','Washington, DC','McDowell',5)
        total=s.total_infantry('USA');before=len(s.deck.discard)
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='McDowell',infantry=5,
                               steps=(move('Washington, DC','Frederick'),))
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.spaces['Frederick'].army,'Army of the Potomac')
        self.assertIsNone(s.spaces['Washington, DC'].army)
        self.assertEqual(s.generals['McDowell']['space'],'Frederick')
        self.assertEqual(s.total_infantry('USA'),total)
        self.assertEqual(len(s.deck.discard),before+1)
        self.assertEqual(r.details['movement_spent'],1)

    def test_occupying_the_enemy_capital_after_a_formal_loss_still_puts_it_to_flight(self):
        # Settled ruling 25: 7.33 leaves the attacker in Richmond (every
        # defender eliminated) even though the defender won the battle.
        from src.simulation.military import _capture_entry
        s=position()
        army(s,'Army of the Potomac','Richmond','McDowell',3)
        s.spaces['Richmond'].pc='USA' if s.spaces['Richmond'].home_side!='USA' else None
        before=s.sw['CSA']['value']
        f={'kind':'ARMY','side':'USA','space':'Richmond','infantry':3,'generals':('McDowell',),'cavalry':(),
           'army':'Army of the Potomac','commander':'McDowell','elite':0}
        entries=[]
        _capture_entry(s,f,'Richmond',[],entries,formal_battle_winner='CSA',battle_occurred=True)
        self.assertTrue(any(e['kind']=='capital_flight' for e in entries))
        self.assertNotEqual(s.capitals['CSA'],'Richmond')
        self.assertLess(s.sw['CSA']['value'],before)

    def test_converting_a_port_displaces_lone_generals_from_its_coastal_fort(self):
        # Settled ruling 20: the ungarrisoned fort is captured with the port,
        # and a Confederate general alone there is displaced (5.74).
        from src.simulation.military import _army_convert
        s=position()
        army(s,'Army of the Potomac','Mobile','McDowell',5)
        lone=next(g for g,x in sorted(s.generals.items()) if x['side']=='CSA' and not x['cavalry'])
        general(s,lone,'Fort Morgan')
        self.assertEqual(s.spaces['Fort Morgan'].control,'CSA')
        f={'kind':'ARMY','side':'USA','space':'Mobile','infantry':5,'generals':('McDowell',),'cavalry':(),
           'army':'Army of the Potomac','commander':'McDowell','elite':0}
        entries=[]
        _army_convert(s,GRAPH,f,'Mobile',lambda work,side,name:True,[],entries,[])
        self.assertEqual(s.spaces['Fort Morgan'].control,'USA')
        self.assertNotIn(lone,s.spaces['Fort Morgan'].generals)
        self.assertEqual(s.generals[lone]['status'],'returning')
        self.assertTrue(any(e['kind']=='enemy_general_displaced' for e in entries))

    def test_army_moves_through_another_friendly_army(self):
        # 5.24: an Army may move through a space with another friendly Army.
        s=position();army(s,'Army of the Potomac','Washington, DC','McDowell',5)
        army(s,'Army of the Tennessee','Frederick','Grant',4)
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='McDowell',infantry=5,
                               steps=(move('Washington, DC','Frederick'),move('Frederick','Gettysburg')))
        play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.spaces['Gettysburg'].army,'Army of the Potomac')
        self.assertEqual(s.spaces['Frederick'].army,'Army of the Tennessee')
        self.assertEqual(s.spaces['Frederick'].infantry['USA'],4)
        self.assertNotIn('transit_with',s.armies['Army of the Potomac'])

    def test_an_army_passing_through_a_friendly_army_can_prepare_a_battle(self):
        from src.simulation.battle import _formation
        s=position();army(s,'Army of the Potomac','Washington, DC','McDowell',5)
        army(s,'Army of the Tennessee','Frederick','Grant',4)
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='McDowell',infantry=5,
                               steps=(move('Washington, DC','Frederick'),))
        f=p.formation();f['space']='Washington, DC'
        relocate_formation(s,f,'Washington, DC','Frederick')
        self.assertEqual(s.armies['Army of the Potomac']['transit_with'],'Army of the Tennessee')
        self.assertEqual(_formation(s,f)['army'],'Army of the Potomac')
        s.validate(in_transit={'space':'Frederick','generals':f['generals'],'sp':5,'army':'Army of the Potomac'})
        # Leaving the host's space by a battle move keeps the host's marker.
        from src.simulation.battle import _relocate
        moving=dict(f);moving['space']='Frederick'
        _relocate(s,moving,'Gettysburg',[])
        self.assertEqual(s.spaces['Frederick'].army,'Army of the Tennessee')
        self.assertEqual(s.spaces['Gettysburg'].army,'Army of the Potomac')
        self.assertNotIn('transit_with',s.armies['Army of the Potomac'])
        s.validate()

    def test_a_response_forecast_marks_the_army_mid_move_at_its_approach(self):
        # The defender's forecast places the moving Army at its approach; the
        # generals already there are not the Army's (5.24), as on the real move.
        from src.simulation.response_policy import ResponsePolicy
        from src.policy import load_dispatches
        s=position();army(s,'Army of the Potomac','Washington, DC','McDowell',5)
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='McDowell',infantry=5,
                               steps=(move('Washington, DC','Frederick'),))
        f=p.formation();f['space']='Washington, DC'
        s.spaces['Frederick'].infantry['USA']=2
        stranger=next(g for g,x in sorted(s.generals.items()) if x['side']=='USA' and not x['cavalry']
                      and not x.get('space') and (x['political'] or 0)>s.generals['McDowell']['political'])
        general(s,stranger,'Frederick')
        enemy=next(o for o,_e in sorted(GRAPH.structural_neighbors('Frederick',mode='land',turn=s.turn))
                   if o not in ('Washington, DC',) and not s.spaces[o].fort and not s.spaces[o].coastal_fort)
        s.spaces[enemy].infantry['CSA']=3
        s.validate()
        dispatch=next(d for d in load_dispatches() if d['side']=='CSA')
        forecast=ResponsePolicy(GRAPH,lambda w,side,n,**k:True)._forecast(s,f,'Frederick',enemy,dispatch)
        self.assertIn('capture_pairs',forecast)

    def test_an_army_mid_move_ignores_the_generals_of_the_space_it_passes(self):
        from src.simulation.battle import _formation
        from src.simulation.military import _mark_transit
        s=position();army(s,'Army of the Potomac','Washington, DC','McDowell',5)
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='McDowell',infantry=5,
                               steps=(move('Washington, DC','Frederick'),))
        f=p.formation();f['space']='Washington, DC'
        s.spaces['Frederick'].infantry['USA']=2
        stranger=next(g for g,x in sorted(s.generals.items()) if x['side']=='USA' and not x['cavalry']
                      and not x.get('space') and (x['political'] or 0)>s.generals['McDowell']['political'])
        s.generals[stranger].update(status='map',space='Frederick',revealed=True)
        s.spaces['Frederick'].generals.append(stranger)
        relocate_formation(s,f,'Washington, DC','Frederick')
        with self.assertRaises(RulesBlocked):
            _formation(s,f)            # read as a detachment that leaves a senior general behind
        _mark_transit(s,f,'Frederick')
        self.assertEqual(_formation(s,f)['army'],'Army of the Potomac')
        # Once the force moves on, a mark naming the old space is ignored.
        from src.simulation.battle import _relocate
        _relocate(s,dict(f),'Gettysburg',[])
        self.assertEqual(s.__dict__['_in_transit']['space'],'Gettysburg')
        s.__dict__['_in_transit']={**s.__dict__['_in_transit'],'space':'Frederick'}
        s.validate()

    def test_two_armies_ending_in_one_space_merge_under_5_24(self):
        # The lower-political commander's Army is removed: 12.7's 10 SW plus
        # its commander's political rating; its SP stay, its generals leave
        # play until next turn (5.24, Q&A 7/2013).
        s=position();army(s,'Army of the Potomac','Washington, DC','McDowell',5)
        army(s,'Army of the Tennessee','Frederick','Grant',4)
        low,high=sorted(('McDowell','Grant'),key=lambda g:(s.generals[g]['political'],g))
        lost={'McDowell':'Army of the Potomac','Grant':'Army of the Tennessee'}[low]
        kept=({'Army of the Potomac','Army of the Tennessee'}-{lost}).pop()
        sw=s.sw['USA']['value']
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='McDowell',infantry=5,
                               steps=(move('Washington, DC','Frederick'),))
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.spaces['Frederick'].army,kept)
        self.assertNotIn(lost,s.armies)
        self.assertIn(lost,[x['name'] for x in s.army_return_track])
        self.assertEqual(s.spaces['Frederick'].infantry['USA'],9)
        self.assertEqual(s.armies[kept]['commander'],high)
        self.assertNotIn(low,s.spaces['Frederick'].generals)
        self.assertEqual((s.generals[low]['status'],s.generals[low]['return_turn']),('returning',s.turn+1))
        base=sum(t['base'] for t in r.details['sw_transactions'] if t['side']=='USA')
        self.assertEqual(base,-10-(s.generals[low]['political'] or 0))
        self.assertLess(s.sw['USA']['value'],sw)

    def test_5_24_removed_army_generals_and_brigade_leave_play(self):
        # 5.24: the removed Army's generals return next turn, a Confederate
        # cavalry general in three turns; its Brigade SP stays as infantry and
        # its elite unit goes with it. The kept Army's generals are untouched.
        from src.simulation.battle import merge_armies
        s=position('CSA',card=4);army(s,'Army of Northern Virginia','Richmond','Lee',6,('Longstreet',))
        army(s,'Army of the Peninsula','Richmond','Hood',3,('Early',))
        cavalry(s,'Stuart','Richmond')
        s.armies['Army of the Peninsula']['cavalry']=['Stuart'];s.armies['Army of the Peninsula']['elite']=1
        s.spaces['Richmond'].army='Army of Northern Virginia'   # the Peninsula Army has just arrived
        s.spaces['Richmond'].infantry['CSA']=9
        tx=[];r=merge_armies(s,'Richmond','CSA','Army of the Peninsula',tx,{})
        self.assertEqual((r['removed'],r['kept']),('Army of the Peninsula','Army of Northern Virginia'))
        self.assertEqual(s.spaces['Richmond'].infantry['CSA'],10)
        self.assertEqual(s.spaces['Richmond'].cavalry,[])
        self.assertNotIn('Stuart',s.cavalry)
        for g,due in (('Hood',s.turn+1),('Early',s.turn+1),('Stuart',s.turn+3)):
            self.assertNotIn(g,s.spaces['Richmond'].generals)
            self.assertEqual((s.generals[g]['status'],s.generals[g]['return_turn']),('returning',due))
        self.assertEqual(sorted(s.spaces['Richmond'].generals),['Lee','Longstreet'])
        self.assertEqual(s.armies['Army of Northern Virginia']['elite'],0)
        self.assertEqual(sum(t['base'] for t in tx),-5-3)
        s.validate()

    def test_wilsons_creek_moves_two_sp_as_a_corps_with_no_general(self):
        # #66: up to two infantry SP from one space move as a Corps (may enter
        # enemy-controlled spaces); the card is spent as its event.
        s=position(card=66);s.spaces['Washington, DC'].infantry['USA']=3
        p=prepare_event_corps_move(s,GRAPH,'USA',66,'Washington, DC',2,(move('Washington, DC','Manassas'),))
        self.assertEqual((p.commander,p.activation_use,p.movement_allowance),(None,'EVENT',8))
        play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.spaces['Manassas'].infantry['USA'],2)
        self.assertIn(66,s.deck.discard)
        too_many=position(card=66);too_many.spaces['Washington, DC'].infantry['USA']=3
        with self.assertRaises(ValueError):
            prepare_event_corps_move(too_many,GRAPH,'USA',66,'Washington, DC',3,(move('Washington, DC','Manassas'),))
        with self.assertRaises(ValueError):
            prepare_event_corps_move(position(card=9),GRAPH,'USA',9,'Washington, DC',2,(move('Washington, DC','Manassas'),))

    def test_no_response_handler_blocks_whole_real_oc(self):
        s=position();army(s,'Army of the Potomac','Washington, DC','McDowell',5)
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='McDowell',infantry=5,
                               steps=(move('Washington, DC','Frederick'),))
        h=s.canonical_hash()
        with self.assertRaises(RulesBlocked):play_prepared_military_move(TurnDriver(s),GRAPH,p)
        self.assertEqual(s.canonical_hash(),h)

    def test_actual_strategy_rating_cannot_be_paid_by_one_oc(self):
        s=position(card=1);army(s,'Army of the Potomac','Washington, DC','McDowell',5)
        with self.assertRaises(ValueError):
            prepare_military_move(s,GRAPH,'USA',1,kind='ARMY',commander='McDowell',infantry=5,
                                  steps=(move('Washington, DC','Frederick'),))

    def test_army_never_gets_friendly_rail_bonus(self):
        s=position();army(s,'Army of the Tennessee','Cincinnati','Grant',7)
        s.spaces['Falmouth'].pc='USA';s.spaces['Lexington, KY'].pc='USA'
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='Grant',infantry=7,
                               steps=(move('Cincinnati','Falmouth'),move('Falmouth','Lexington, KY')))
        self.assertFalse(p.rail_bonus);self.assertEqual(p.movement_allowance,6)

    def test_corps_friendly_rail_bonus_is_two_not_double(self):
        s=position();general(s,'Burnside','Cincinnati');s.spaces['Cincinnati'].infantry['USA']=3
        s.spaces['Falmouth'].pc='USA';s.spaces['Lexington, KY'].pc='USA'
        p=prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander='Burnside',infantry=3,
                               steps=(move('Cincinnati','Falmouth'),move('Falmouth','Lexington, KY')))
        self.assertTrue(p.rail_bonus);self.assertEqual(p.movement_allowance,10)

    def test_neutral_rail_space_removes_bonus(self):
        s=position();general(s,'Burnside','Cincinnati');s.spaces['Cincinnati'].infantry['USA']=3
        p=prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander='Burnside',infantry=3,
                               steps=(move('Cincinnati','Falmouth'),))
        self.assertFalse(p.rail_bonus);self.assertEqual(p.movement_allowance,8)

    def test_corps_cannot_take_higher_ranked_origin_companion(self):
        s=position();general(s,'Burnside','Cincinnati');general(s,'Fremont','Cincinnati')
        s.spaces['Cincinnati'].infantry['USA']=2
        with self.assertRaises(ValueError):
            prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander='Burnside',infantry=2,
                                  companions=('Fremont',),steps=(move('Cincinnati','Falmouth'),))

    def test_corps_can_pick_up_higher_general_after_leaving_origin(self):
        #Official5.32 example: Burnside leaves Fremont/oneSP, returns and
        #picks both up. Physical legality is distinct from the paper policy's
        #preference against collection loops.
        s=position();general(s,'Burnside','Cincinnati');general(s,'Fremont','Cincinnati')
        s.spaces['Cincinnati'].infantry['USA']=1
        p=prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander='Burnside',infantry=0,
            steps=(move('Cincinnati','Falmouth'),move('Falmouth','Cincinnati'),
                   MilitaryStep('transfer',pickup_infantry=1,pickup_generals=('Fremont',))))
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(r.details['formation']['infantry'],1)
        self.assertEqual(r.details['formation']['generals'],('Burnside','Fremont'))
        self.assertEqual(s.spaces['Cincinnati'].infantry['USA'],1)

    def test_whole_general_only_move_directs_to_actual_reorganization_permissions(self):
        s=position();general(s,'Burnside','Cincinnati')
        s.spaces['Cincinnati'].fort='USA';s.available_forts['USA']-=1
        s.spaces['Falmouth'].fort='USA';s.available_forts['USA']-=1;s.spaces['Falmouth'].pc='USA'
        steps=tuple(move('Cincinnati','Falmouth') if i%2==0 else move('Falmouth','Cincinnati') for i in range(11))
        with self.assertRaises(RulesBlocked) as exc:
            prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander='Burnside',infantry=0,steps=steps)
        self.assertEqual(exc.exception.subsystem,'general_only_reorganization')

    def test_army_second_in_command_cannot_detach(self):
        s=position();army(s,'Army of the Tennessee','Cincinnati','Grant',7,('Sherman','Thomas'))
        highest=max(('Sherman','Thomas'),key=lambda g:s.generals[g]['political'])
        with self.assertRaises(ValueError):
            prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander=highest,infantry=2,
                                  steps=(move('Cincinnati','Falmouth'),))

    def test_second_in_command_changes_when_higher_general_is_picked_up(self):
        s=position();army(s,'Army of the Tennessee','Cincinnati','Grant',5,('Sherman','Thomas'))
        general(s,'Fremont','Falmouth');s.spaces['Falmouth'].infantry['USA']=1;s.spaces['Falmouth'].pc='USA'
        s.spaces['Lexington, KY'].pc='USA'
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='Grant',infantry=5,
            steps=(move('Cincinnati','Falmouth'),MilitaryStep('transfer',pickup_generals=('Fremont',)),
                   MilitaryStep('transfer',drop_generals=('Sherman',),drop_infantry=1),
                   move('Falmouth','Lexington, KY')))
        play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.generals['Sherman']['space'],'Falmouth')
        self.assertEqual(s.generals['Fremont']['space'],'Lexington, KY')
        self.assertEqual(s.spaces['Falmouth'].infantry['USA'],2)

    def test_new_highest_noncommanding_general_cannot_be_dropped(self):
        s=position();army(s,'Army of the Tennessee','Cincinnati','Grant',5,('Sherman','Thomas'))
        general(s,'Fremont','Falmouth');s.spaces['Falmouth'].infantry['USA']=1;s.spaces['Falmouth'].pc='USA'
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='Grant',infantry=5,
            steps=(move('Cincinnati','Falmouth'),MilitaryStep('transfer',pickup_generals=('Fremont',)),
                   MilitaryStep('transfer',drop_generals=('Fremont',),drop_infantry=1)))
        h=s.canonical_hash()
        with self.assertRaises(ValueError):play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.canonical_hash(),h)

    def test_army_cavalry_without_political_rating_does_not_enter_second_rank(self):
        s=position();army(s,'Army of the Tennessee','Cincinnati','Grant',5,('Sherman',))
        cavalry(s,'Pleasonton','Cincinnati')
        s.armies['Army of the Tennessee']['cavalry']=['Pleasonton']
        s.armies['Army of the Tennessee']['subordinates'].append('Pleasonton')
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='Grant',infantry=5,
            cavalry=('Pleasonton',),steps=(move('Cincinnati','Falmouth'),))
        play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.cavalry['Pleasonton']['space'],'Falmouth')
        self.assertEqual(p.second_in_command,'Sherman')

    def test_default_army_command_precedence_ignores_unranked_cavalry(self):
        s=position();general(s,'Burnside','Cincinnati');s.spaces['Cincinnati'].infantry['USA']=2
        s.spaces['Falmouth'].infantry['USA']=1;s.spaces['Falmouth'].pc='USA'
        s.spaces['Falmouth'].army='Army of the Tennessee'
        s.armies['Army of the Tennessee']={'side':'USA','space':'Falmouth','commander':None,
                                          'subordinates':[],'cavalry':[],'elite':0}
        cavalry(s,'Pleasonton','Cairo')
        p=prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander='Burnside',infantry=2,
                               steps=(move('Cincinnati','Falmouth'),))
        play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.armies['Army of the Tennessee']['commander'],'Burnside')
        self.assertEqual(s.sw['USA'],{'value':100,'direction':'-'})

    def test_inactive_general_cannot_be_left_without_sp(self):
        s=position();general(s,'Burnside','Cincinnati');general(s,'Fremont','Cincinnati')
        s.spaces['Cincinnati'].infantry['USA']=1
        p=prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander='Burnside',infantry=1,
                               steps=(move('Cincinnati','Falmouth'),))
        h=s.canonical_hash()
        with self.assertRaises(ValueError):play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.canonical_hash(),h)

    def test_corps_pickups_and_drops_keep_exact_actual_sp(self):
        s=position();general(s,'Burnside','Cincinnati');s.spaces['Cincinnati'].infantry['USA']=3
        s.spaces['Falmouth'].infantry['USA']=2;s.spaces['Falmouth'].pc='USA'
        s.spaces['Lexington, KY'].pc='USA'
        p=prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander='Burnside',infantry=3,
            steps=(move('Cincinnati','Falmouth'),MilitaryStep('transfer',drop_infantry=1,pickup_infantry=2),
                   move('Falmouth','Lexington, KY')))
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.spaces['Falmouth'].infantry['USA'],1)
        self.assertEqual(s.spaces['Lexington, KY'].infantry['USA'],4)
        self.assertEqual(s.total_infantry('USA'),5)
        self.assertEqual(r.details['movement_spent'],2)

    def test_corps_cannot_exceed_capacity_during_pickup(self):
        s=position();general(s,'Burnside','Cincinnati');s.spaces['Cincinnati'].infantry['USA']=6
        s.spaces['Falmouth'].infantry['USA']=1;s.spaces['Falmouth'].pc='USA'
        p=prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander='Burnside',infantry=6,
            steps=(move('Cincinnati','Falmouth'),MilitaryStep('transfer',pickup_infantry=1)))
        h=s.canonical_hash()
        with self.assertRaises(ValueError):play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.canonical_hash(),h)

    def test_neutral_army_conversion_cost_has_no_invented_sw(self):
        s=position();army(s,'Army of the Tennessee','Falmouth','Grant',5)
        s.spaces['Falmouth'].pc='USA'
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='Grant',infantry=5,
            steps=(move('Falmouth','Lexington, KY'),MilitaryStep('convert')))
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,loc=lambda w,side,n:True,response=isolated_passage)
        self.assertEqual(s.spaces['Lexington, KY'].pc,'USA')
        self.assertEqual(r.details['movement_spent'],2)
        self.assertEqual(s.sw['USA']['value'],100)

    def test_resource_conversion_actual_five_sw_value_and_weapons_removed_once(self):
        s=position();army(s,'Army of the Tennessee','Murfreesboro','Grant',5)
        s.spaces['Murfreesboro'].pc='USA'
        s.spaces['Nashville'].naval_weapons={'ironclad':'CSA'}
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='Grant',infantry=5,
            steps=(move('Murfreesboro','Nashville'),MilitaryStep('convert')))
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,loc=lambda *args:True,response=isolated_passage)
        self.assertTrue(s.spaces['Nashville'].resource_destroyed)
        self.assertEqual(s.spaces['Nashville'].resource_value,5)
        self.assertEqual(s.sw['USA'],{'value':107,'direction':'+'})
        self.assertEqual(s.sw['CSA'],{'value':92,'direction':'-'})
        self.assertEqual(s.spaces['Nashville'].naval_weapons,{})
        self.assertEqual(r.details['movement_spent'],2)

    def test_army_conversion_unknown_supply_rolls_back(self):
        s=position();army(s,'Army of the Tennessee','Falmouth','Grant',5);s.spaces['Falmouth'].pc='USA'
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='Grant',infantry=5,
            steps=(move('Falmouth','Lexington, KY'),MilitaryStep('convert')))
        h=s.canonical_hash()
        with self.assertRaises(RulesBlocked):
            play_prepared_military_move(TurnDriver(s),GRAPH,p,loc=lambda w,side,n:None,response=isolated_passage)
        self.assertEqual(s.canonical_hash(),h)

    def test_cavalry_removes_pc_without_invented_movement_cost(self):
        s=position('CSA');cavalry(s,'Stuart','Winchester, VA');s.spaces['Winchester, VA'].pc='USA'
        p=prepare_military_move(s,GRAPH,'CSA',9,kind='CAVALRY',commander='Stuart',infantry=0,
            cavalry=('Stuart',),steps=(MilitaryStep('remove_pc'),))
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertIsNone(s.spaces['Winchester, VA'].pc)
        self.assertEqual(r.details['movement_spent'],0)
        self.assertEqual(s.total_infantry('CSA'),0)
        self.assertEqual(s.cavalry['Stuart']['sp'],1)

    def test_a_pc_removal_the_live_position_no_longer_allows_is_skipped(self):
        # Settled ruling 19: the PC went before the raid reached it.
        s=position('CSA');cavalry(s,'Stuart','Winchester, VA');s.spaces['Winchester, VA'].pc=None
        p=prepare_military_move(s,GRAPH,'CSA',9,kind='CAVALRY',commander='Stuart',infantry=0,
            cavalry=('Stuart',),steps=(MilitaryStep('remove_pc'),))
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertTrue(any(e['kind']=='pc_removal_not_possible' for e in r.details['entries']))

    def test_cavalry_never_places_enemy_home_pc(self):
        s=position('CSA');cavalry(s,'Stuart','Frederick')
        p=prepare_military_move(s,GRAPH,'CSA',9,kind='CAVALRY',commander='Stuart',infantry=0,
            cavalry=('Stuart',),steps=(MilitaryStep('remove_pc'),))
        h=s.canonical_hash()
        with self.assertRaises(ValueError):play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.canonical_hash(),h)

    def test_b_and_o_is_not_ordinary_strategy_connection(self):
        s=position();general(s,'Burnside','Harpers Ferry');s.spaces['Harpers Ferry'].infantry['USA']=1
        with self.assertRaises(ValueError):
            prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander='Burnside',infantry=1,
                                  steps=(move('Harpers Ferry','Grafton'),))

    def test_actual_northeast_alabama_path_csa_three_oc_only(self):
        s=position('CSA');general(s,'J. Johnston','Jacksonville, AL');s.spaces['Jacksonville, AL'].infantry['CSA']=2
        p=prepare_military_move(s,GRAPH,'CSA',9,kind='CORPS',commander='J. Johnston',infantry=2,
                               steps=(move('Jacksonville, AL','Kingston, GA','special_path'),))
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(r.details['endpoint'],'Kingston, GA')
        s=position('CSA',2);general(s,'J. Johnston','Jacksonville, AL');s.spaces['Jacksonville, AL'].infantry['CSA']=2
        with self.assertRaises(ValueError):
            prepare_military_move(s,GRAPH,'CSA',2,kind='CORPS',commander='J. Johnston',infantry=2,
                                  steps=(move('Jacksonville, AL','Kingston, GA','special_path'),))

    def test_csa_cannot_cross_into_union_fort_even_if_oracle_says_yes(self):
        s=position('CSA');general(s,'J. Johnston','Manassas');s.spaces['Manassas'].infantry['CSA']=2
        s.spaces['Washington, DC'].fort='USA';s.available_forts['USA']-=1
        p=prepare_military_move(s,GRAPH,'CSA',9,kind='CORPS',commander='J. Johnston',infantry=2,
                               steps=(move('Manassas','Washington, DC'),))
        h=s.canonical_hash()
        with self.assertRaises(ValueError):
            play_prepared_military_move(TurnDriver(s),GRAPH,p,crossing=lambda *args:True,response=isolated_passage)
        self.assertEqual(s.canonical_hash(),h)

    def test_csa_unknown_crossing_is_not_permission(self):
        s=position('CSA');general(s,'J. Johnston','Manassas');s.spaces['Manassas'].infantry['CSA']=2
        p=prepare_military_move(s,GRAPH,'CSA',9,kind='CORPS',commander='J. Johnston',infantry=2,
                               steps=(move('Manassas','Washington, DC'),))
        h=s.canonical_hash()
        with self.assertRaises(RulesBlocked):
            play_prepared_military_move(TurnDriver(s),GRAPH,p,crossing=lambda *args:None,response=isolated_passage)
        self.assertEqual(s.canonical_hash(),h)

    def test_stale_plan_and_wrong_edge_never_spend_card(self):
        s=position();army(s,'Army of the Potomac','Washington, DC','McDowell',5)
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='McDowell',infantry=5,
                               steps=(move('Washington, DC','Frederick'),))
        s.spaces['Frederick'].pc='CSA';h=s.canonical_hash()
        with self.assertRaises(RulesBlocked):play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertEqual(s.canonical_hash(),h)

    def test_army_creation_real_cost_and_political_penalty(self):
        s=position(card=2);general(s,'Buell','Cincinnati');general(s,'Fremont','St. Louis')
        s.spaces['Cincinnati'].infantry['USA']=5;s.spaces['St. Louis'].infantry['USA']=1
        r=play_create_army(TurnDriver(s),'USA',2,'Cincinnati','Army of the Cumberland','Buell',lambda *args:True)
        self.assertEqual(s.armies['Army of the Cumberland']['commander'],'Buell')
        self.assertEqual(s.sw['USA'],{'value':98,'direction':'-'})
        self.assertEqual(r.details['higher_map_generals'],['Fremont'])
        self.assertIn(2,s.deck.discard)

    def test_army_creation_cannot_promote_lower_political_general(self):
        s=position(card=2);general(s,'Buell','Cincinnati');general(s,'Burnside','Cincinnati')
        s.spaces['Cincinnati'].infantry['USA']=5
        s.generals['Burnside']['political']=5
        h=s.canonical_hash()
        with self.assertRaises(ValueError):
            play_create_army(TurnDriver(s),'USA',2,'Cincinnati','Army of the Cumberland','Burnside',lambda *args:True)
        self.assertEqual(s.canonical_hash(),h)

    def test_army_cooling_marker_and_unknown_loc_block(self):
        s=position(card=2);general(s,'Buell','Cincinnati');s.spaces['Cincinnati'].infantry['USA']=5
        s.army_return_track=[{'side':'USA','name':'Army of the Cumberland','return_turn':2}]
        with self.assertRaises(ValueError):
            play_create_army(TurnDriver(s),'USA',2,'Cincinnati','Army of the Cumberland','Buell',lambda *args:True)
        s.army_return_track=[];h=s.canonical_hash()
        with self.assertRaises(RulesBlocked):
            play_create_army(TurnDriver(s),'USA',2,'Cincinnati','Army of the Cumberland','Buell',lambda *args:None)
        self.assertEqual(s.canonical_hash(),h)

    def test_fort_construction_real_counter_and_faction_cost(self):
        s=position(card=1)
        play_build_fort(TurnDriver(s),'USA',1,'Cincinnati',lambda *args:True)
        self.assertEqual(s.spaces['Cincinnati'].fort,'USA');self.assertEqual(s.available_forts['USA'],11)
        s=position('CSA',2);h=s.canonical_hash()
        with self.assertRaises(ValueError):play_build_fort(TurnDriver(s),'CSA',2,'Richmond',lambda *args:True)
        self.assertEqual(s.canonical_hash(),h)

    def test_campaign_activation_does_not_pay_or_advance_normal_clock_twice(self):
        s=position(card=85);army(s,'Army of the Potomac','Washington, DC','McDowell',5)
        s.deck.reserve('USA',85,'EC',kind='normal')
        p=prepare_campaign_military_move(s,GRAPH,'USA',85,kind='ARMY',commander='McDowell',infantry=5,
                                        steps=(move('Washington, DC','Frederick'),))
        r=execute_prepared_military_activation(s,GRAPH,p,response=isolated_passage)
        self.assertEqual(s.normal_round['USA'],0);self.assertEqual(s.strategy_round,0)
        self.assertEqual(s.deck.resolving[0]['card'],85);self.assertNotIn(85,s.deck.discard)
        self.assertEqual(r.details['endpoint'],'Frederick')

    def test_campaign_cannot_manufacture_outer_event_authority(self):
        s=position(card=85);army(s,'Army of the Potomac','Washington, DC','McDowell',5)
        with self.assertRaises(ValueError):
            prepare_campaign_military_move(s,GRAPH,'USA',85,kind='ARMY',commander='McDowell',infantry=5,
                                            steps=(move('Washington, DC','Frederick'),))

    def test_actual_battle_adapter_preserves_nashville_forced_stop(self):
        from src.simulation.battle import resolve_land_battle
        from src.simulation.responses import RetreatCandidate, RetreatChoices
        from tests.simulation.test_battle import roll_seed
        s=position();army(s,'Army of the Potomac','Clarksville, TN','Grant',6,('Sherman','Thomas'))
        s.armies['Army of the Potomac']['elite']=1;s.spaces['Clarksville, TN'].pc='USA'
        general(s,'J. Johnston','Nashville');s.spaces['Nashville'].infantry['CSA']=4
        s.dice_rng_state=random.Random(roll_seed(1,1,4,4)).getstate()
        def retreat(w,side,battle_space,origin):
            c=RetreatCandidate('Murfreesboro','reviewed-Nashville-Murfreesboro','land',1,side,True,False)
            return RetreatChoices(side,battle_space,origin,w.canonical_hash(),(c,))
        def decline(*args):
            return {'implemented':True,'source_sections':('4.25','5.81','7.2'),
                    'reason':'Declared legal human choice to decline optional reactions in this constructed activation'}
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='Grant',infantry=6,elite=1,
            steps=(move('Clarksville, TN','Nashville'),MilitaryStep('convert')))
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=decline,battle=resolve_land_battle,
            context={'battle_supply':{'USA':True,'CSA':True},
                     'supply_evidence':{'USA':{'fixture':'UnionPC Clarksville approach'},'CSA':{'fixture':'NashvilleCSA resource source'}},
                     'intercepted':True,'retreat_provider':retreat})
        self.assertEqual(r.details['stopped'],'battle_stop')
        self.assertEqual(s.spaces['Nashville'].infantry['USA'],5)
        self.assertEqual(s.spaces['Murfreesboro'].infantry['CSA'],1)
        self.assertEqual(s.spaces['Nashville'].control,'CSA')
        self.assertEqual(r.details['movement_spent'],1)

    def test_empty_counterfort_entry_removes_real_counter_and_awards_sw(self):
        s=position();general(s,'Sherman','Hanover');s.spaces['Hanover'].infantry['USA']=2
        s.spaces['Hanover'].pc='USA';s.spaces['Richmond'].fort='CSA';s.available_forts['CSA']-=1
        p=prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander='Sherman',infantry=2,
                               steps=(move('Hanover','Richmond'),))
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=isolated_passage)
        self.assertIsNone(s.spaces['Richmond'].fort)
        self.assertEqual(s.fort_return_track,[{'side':'CSA','return_turn':2}])
        self.assertEqual(s.sw['USA'],{'value':103,'direction':'+'})
        #Fort loss100+ ->96-, then actual capitalflight ->81-.
        self.assertEqual(s.sw['CSA'],{'value':81,'direction':'-'})
        self.assertIsNone(s.capitals['CSA'])
        self.assertEqual(s.spaces['Richmond'].control,'CSA')
        self.assertEqual(r.details['movement_spent'],1)

    def test_real_overrun_has_no_crt_and_qualifies_actual_held_ep(self):
        s=position();army(s,'Army of the Tennessee','Bowling Green','Grant',11)
        s.spaces['Bowling Green'].pc='USA';s.spaces['Clarksville, TN'].infantry['CSA']=1
        s.deck.draw_pile.remove(81);s.hands['USA'].append(81)
        before_rng=deepcopy(s.dice_rng_state)
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='Grant',infantry=11,
            steps=(move('Bowling Green','Clarksville, TN'),MilitaryStep('convert')))
        def decline(*args):return {'implemented':True,'source_sections':('5.72','7.2'),'reason':'No defending general or cavalry; declared fixture has no response cards'}
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,loc=lambda *args:True,response=decline)
        self.assertEqual(s.spaces['Clarksville, TN'].infantry,{'USA':11,'CSA':0})
        self.assertEqual(s.spaces['Clarksville, TN'].control,'USA')
        self.assertEqual(s.dice_rng_state,before_rng)
        self.assertTrue(s.ep_qualified_while_held)
        self.assertEqual([x['kind'] for x in r.details['entries']].count('overrun'),1)

    def test_movement_interrupt_limit_stops_without_rolling_back_completed_entry(self):
        s=position();general(s,'Burnside','Cincinnati');s.spaces['Cincinnati'].infantry['USA']=3
        p=prepare_military_move(s,GRAPH,'USA',9,kind='CORPS',commander='Burnside',infantry=3,
            steps=(move('Cincinnati','Falmouth'),move('Falmouth','Lexington, KY')))
        def first_only(*args):
            return {'implemented':True,'source_sections':('4.25','Strategy card7'),
                    'movement_limit':1,'reason':'Declared already-paid MudMarch adapter outcome'}
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=first_only)
        self.assertEqual(r.details['stopped'],'movement_limit')
        self.assertEqual(s.spaces['Falmouth'].infantry['USA'],3)
        self.assertEqual(s.spaces['Lexington, KY'].infantry['USA'],0)
        self.assertIn(9,s.deck.discard)

    def test_a_move_stopped_short_in_a_full_friendly_stack_sheds_generals(self):
        # Settled ruling 21: stopped by a response in a friendly stack that the
        # move puts over the 5.34 limit, the stack sheds the excess generals.
        s=position('CSA')
        general(s,'Lee','Richmond');general(s,'Longstreet','Richmond');s.spaces['Richmond'].infantry['CSA']=1
        general(s,'Jackson','Hanover');general(s,'Ewell','Hanover');s.spaces['Hanover'].infantry['CSA']=1
        s.validate()
        beyond=next(o for o,_e in sorted(GRAPH.structural_neighbors('Hanover',mode='land',turn=s.turn))
                    if o not in ('Richmond',) and not s.spaces[o].infantry['USA'])
        p=prepare_military_move(s,GRAPH,'CSA',9,kind='CORPS',commander='Lee',infantry=1,companions=('Longstreet',),
                               steps=(move('Richmond','Hanover'),move('Hanover',beyond)))
        def stop(w,f,a,b,e,c):
            return {'implemented':True,'source_sections':('test',),'stop':c['window']!='activation' and b==beyond}
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=stop)
        self.assertEqual(r.details['endpoint'],'Hanover')
        self.assertLessEqual(len(s.spaces['Hanover'].generals),s.spaces['Hanover'].infantry['CSA']+1)
        s.validate()

    def test_real_empty_haversacks_cancels_before_any_board_effect(self):
        from src.simulation.responses import MoveWindow,response_options,apply_response
        s=position('CSA');general(s,'J. Johnston','Richmond');s.spaces['Richmond'].infantry['CSA']=2
        s.deck.draw_pile.remove(1);s.hands['USA'].append(1)
        p=prepare_military_move(s,GRAPH,'CSA',9,kind='CORPS',commander='J. Johnston',infantry=2,
                               steps=(move('Richmond','Hanover'),))
        before_rng=deepcopy(s.dice_rng_state)
        def cancel(w,f,a,b,e,c):
            self.assertEqual(c['window'],'activation')
            window=MoveWindow(c['move_id'],'CSA','activation','land',9,'OC',
                              commander='J. Johnston',origin=a,destination=b,attacker_formation=f)
            option=response_options(w.public_view('USA'),'USA',window)[0]
            out=apply_response(TurnDriver(w),'USA',option,window)
            return {'implemented':True,'source_sections':('4.25','Strategy card1'),
                    'cancelled':out.cancelled,'paid_card':out.card_number}
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=cancel)
        self.assertEqual(r.details['stopped'],'response_cancelled')
        self.assertEqual(s.spaces['Richmond'].infantry['CSA'],2)
        self.assertEqual(s.spaces['Hanover'].infantry['CSA'],0)
        self.assertEqual(set(s.deck.discard),{1,9})
        self.assertEqual(s.normal_round,{'USA':0,'CSA':1})
        self.assertEqual(s.dice_rng_state,before_rng)

    def test_real_mud_march_counts_army_conversion_as_first_expenditure(self):
        from src.simulation.responses import MoveWindow,response_options,apply_response
        s=position();army(s,'Army of the Tennessee','Lexington, KY','Grant',5)
        s.deck.draw_pile.remove(7);s.hands['CSA'].append(7)
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='Grant',infantry=5,
            steps=(MilitaryStep('convert'),move('Lexington, KY','Falmouth')))
        def mud(w,f,a,b,e,c):
            result={'implemented':True,'source_sections':('4.25','5.26')}
            if c['window']=='before_expenditure':
                window=MoveWindow(c['move_id'],'USA',c['window'],'land',9,'OC',commander='Grant',
                                  spent=c['movement_spent'],origin=a,destination=b,attacker_formation=f)
                options=response_options(w.public_view('CSA'),'CSA',window)
                if options:
                    out=apply_response(TurnDriver(w),'CSA',options[0],window)
                    result['movement_limit']=out.movement_limit
            return result
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,loc=lambda *args:True,response=mud)
        self.assertEqual(s.spaces['Lexington, KY'].control,'USA')
        self.assertEqual(s.spaces['Lexington, KY'].infantry['USA'],5)
        self.assertEqual(s.spaces['Falmouth'].infantry['USA'],0)
        self.assertEqual(set(s.deck.discard),{7,9})
        self.assertEqual(r.details['movement_spent'],1)
        self.assertEqual(r.details['movement_allowance'],1)
        self.assertEqual(s.normal_round,{'USA':1,'CSA':0})

    def test_real_quaker_guns_battle_window_pays_card_and_draws_printed_replacement(self):
        from src.simulation.responses import MoveWindow,response_options,apply_response
        from src.simulation.battle import resolve_land_battle
        from tests.simulation.test_battle import roll_seed
        s=position();army(s,'Army of the Potomac','Murfreesboro','Grant',6,('Sherman','Thomas'))
        s.spaces['Murfreesboro'].pc='USA';s.spaces['Nashville'].infantry['CSA']=1
        s.spaces['Nashville'].fort='CSA';s.available_forts['CSA']-=1
        s.deck.draw_pile.remove(130);s.hands['USA'].append(130)
        expected_draw=s.deck.draw_pile[-1];draws=s.deck.draws
        s.dice_rng_state=random.Random(roll_seed(1,1)).getstate()
        p=prepare_military_move(s,GRAPH,'USA',9,kind='ARMY',commander='Grant',infantry=6,
                               steps=(move('Murfreesboro','Nashville'),))
        def quaker(w,f,a,b,e,c):
            result={'implemented':True,'source_sections':('4.25','Strategy card130')}
            if c['window']=='battle_start':
                window=MoveWindow(c['move_id'],'USA','battle_start','land',9,'OC',commander='Grant',
                                  origin=a,destination=b,attacker_formation=f,confederate_fort=True)
                option=next(x for x in response_options(w.public_view('USA'),'USA',window) if x.card_number==130)
                out=apply_response(TurnDriver(w),'USA',option,window)
                c['responses']=(out.battle_effects,)
            return result
        r=play_prepared_military_move(TurnDriver(s),GRAPH,p,response=quaker,battle=resolve_land_battle,
            context={'battle_supply':{'USA':True,'CSA':True},
                     'supply_evidence':{'USA':{'fixture':'ActualUSA Murfreesboro approach'},'CSA':{'fixture':'NashvilleCSAresource'}}})
        self.assertIn(130,s.deck.removed)
        self.assertIn(expected_draw,s.hands['USA']);self.assertEqual(s.deck.draws,draws+1)
        self.assertEqual(s.normal_round,{'USA':1,'CSA':0})
        self.assertIsNone(s.spaces['Nashville'].fort)
        battle_record=next(x for x in r.details['entries'] if x['kind']=='battle')
        self.assertEqual(battle_record['details']['drm']['CSA']['parts']['fort'],0)


if __name__=='__main__':unittest.main()
