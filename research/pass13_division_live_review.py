"""Independent live-Division source contracts; constructed actions, not games."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import random
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.simulation.state import new_1861_state,RulesBlocked
from src.simulation.graph import MapGraph
from src.simulation.runner import attach_known_map_properties
from src.simulation.controller import initialize_dispatches,prepare_normal_dispatch
from src.simulation.turns import TurnDriver
from src.simulation.services import RulesServices
from src.simulation.military import MilitaryStep
from src.simulation.division_live import prepare_division_move,play_prepared_division_move

G=MapGraph.load()
OBSERVATIONS={}


def initial(side='USA',card=64):
    s=new_1861_state(713);attach_known_map_properties(s,G)
    s.deck.draw_pile.remove(card);s.hands[side].append(card)
    s.phase='strategy';s.current_side=side
    initialize_dispatches(s);prepare_normal_dispatch(s)
    s.validate();return s


def fixture(side='USA',card=64):
    s=initial(side,card)
    for space in s.spaces.values():
        space.infantry={'USA':0,'CSA':0};space.generals=[];space.army=None;space.cavalry=[]
    s.armies={};s.cavalry={}
    for g in s.generals.values():g.update(status='future',space=None,revealed=False)
    s.validate();return s


def general(s,name,space):
    s.generals[name].update(status='map',space=space,revealed=True)
    s.spaces[space].generals.append(name)


def army(s,name,space,side,count,commander=None):
    s.spaces[space].infantry[side]+=count;s.spaces[space].army=name
    if commander is not None:general(s,commander,space)
    s.armies[name]={'side':side,'space':space,'commander':commander,
                    'subordinates':[],'cavalry':[],'elite':0}


def move(a,b,mode=None):
    candidates=[e for e in G.edges if {e['a'],e['b']}=={a,b} and
                (mode in e['modes'] if mode else bool({'rail','road'}&set(e['modes'])))]
    e=sorted(candidates,key=lambda e:e['source_record_id'])[0]
    mode=mode or ('rail' if 'rail'in e['modes'] else 'road')
    return MilitaryStep('move',b,e['source_record_id'],mode)


def sequence(*spaces):
    return tuple(move(a,b) for a,b in zip(spaces,spaces[1:]))


def execute(s,p,*,response=None,crossing=None,battle=None,loc=None,complete=True):
    services=RulesServices(s,G,local_connectivity_complete=complete)
    bridge=services.enable_responses()
    return play_prepared_division_move(TurnDriver(s),G,p,loc or services.supply,
               crossing=crossing or services.crossing,response=response or bridge,
               battle=battle or services.battle)


def dice(*values):
    for seed in range(100000):
        r=random.Random(seed)
        if tuple(r.randint(1,6) for _ in values)==values:return random.Random(seed).getstate()
    raise AssertionError('No fixed illustrative d6 sequence')


def late_rail_fixture(length):
    #Printed Baltimore-Frederick rail stays entirely friendly. Winchester is
    #adjacent to Harpers Ferry, so this interceptor first gets an entry window
    #on the final sixth/seventh MP; no earlier opportunity is suppressed.
    s=fixture();origin='Baltimore' if length==6 else 'Frederick'
    s.spaces[origin].infantry['USA']=1
    general(s,'J. Johnston','Winchester, VA');s.spaces['Winchester, VA'].infantry['CSA']=4
    s.dice_rng_state=dice(1,1,1)
    path=[origin]
    for _ in range(length-1):path.append('Baltimore' if path[-1]=='Frederick' else 'Frederick')
    path.append('Harpers Ferry')
    return s,tuple(path)


def intercept_fixture():
    s=fixture();s.spaces['Frederick'].infantry['USA']=1
    general(s,'J. Johnston','Winchester, VA');s.spaces['Winchester, VA'].infantry['CSA']=4
    s.dice_rng_state=dice(1,1,1)
    return s


class IndependentLiveDivision(unittest.TestCase):
    def test_actual_cincinnati_charleston_four_edge_action_preserves_whole_starting_board(self):
        s=initial();before_pc={n:t.pc for n,t in s.spaces.items()};before_rng=deepcopy(s.dice_rng_state)
        before_generals={n:g.get('space') for n,g in s.generals.items()}
        p=prepare_division_move(s,G,'USA',64,'Cincinnati',1,
            sequence('Cincinnati','Washington, OH','Jackson, OH','Parkersburg','Charleston, WV'))
        r=execute(s,p)
        self.assertEqual(r.details['movement_spent'],4);self.assertEqual(r.details['movement_allowance'],5)
        self.assertFalse(p.rail_bonus)
        self.assertEqual(s.spaces['Cincinnati'].infantry['USA'],0)
        self.assertEqual(s.spaces['Charleston, WV'].infantry['USA'],1)
        self.assertEqual((s.total_infantry('USA'),s.total_infantry('CSA')),(19,13))
        self.assertEqual({n:t.pc for n,t in s.spaces.items()},before_pc)
        self.assertEqual({n:g.get('space') for n,g in s.generals.items()},before_generals)
        self.assertEqual(s.dice_rng_state,before_rng)
        self.assertEqual(s.deck.discard,[64]);self.assertEqual(s.normal_round,{'USA':1,'CSA':0})
        OBSERVATIONS['actual_cincinnati_charleston']={'endpoint':r.details['endpoint'],
            'movement_spent':r.details['movement_spent'],'post_state_hash':s.canonical_hash(),
            'paid_cards':list(s.deck.discard),'infantry_totals':{'USA':19,'CSA':13}}

    def test_division_drops_exact_infantry_without_pickups_or_pc(self):
        s=fixture(card=9);s.spaces['Cincinnati'].infantry['USA']=3
        steps=(move('Cincinnati','Washington, OH'),MilitaryStep('transfer',drop_infantry=1),
               move('Washington, OH','Jackson, OH'),MilitaryStep('transfer',drop_infantry=1),
               move('Jackson, OH','Parkersburg'),MilitaryStep('transfer',drop_infantry=1))
        p=prepare_division_move(s,G,'USA',9,'Cincinnati',3,steps)
        r=execute(s,p)
        self.assertEqual(s.total_infantry('USA'),3)
        self.assertEqual([s.spaces[n].infantry['USA'] for n in ('Washington, OH','Jackson, OH','Parkersburg')],[1,1,1])
        self.assertIsNone(s.spaces['Parkersburg'].pc)
        self.assertEqual(r.details['movement_spent'],3)
        self.assertEqual(r.details['stopped'],'all_sp_dropped')

    def test_pickup_and_pc_instructions_are_rejected_before_payment(self):
        s=fixture();s.spaces['Cincinnati'].infantry['USA']=1;s.spaces['Washington, OH'].infantry['USA']=1
        before=s.to_dict()
        for action in (MilitaryStep('transfer',pickup_infantry=1),MilitaryStep('convert')):
            with self.assertRaises(ValueError):
                prepare_division_move(s,G,'USA',64,'Cincinnati',1,(move('Cincinnati','Washington, OH'),action))
            self.assertEqual(s.to_dict(),before)

    def test_real_ops_cap_does_not_create_sp_and_three_oc_can_move_one(self):
        s=fixture();s.spaces['Cincinnati'].infantry['USA']=2
        with self.assertRaises(ValueError):prepare_division_move(s,G,'USA',64,'Cincinnati',2,sequence('Cincinnati','Washington, OH'))
        s=fixture(card=9);s.spaces['Cincinnati'].infantry['USA']=1
        p=prepare_division_move(s,G,'USA',9,'Cincinnati',1,sequence('Cincinnati','Washington, OH'))
        execute(s,p);self.assertEqual(s.total_infantry('USA'),1);self.assertIn(9,s.deck.discard)

    def test_friendly_rail_division_has_seven_not_ten_or_unlimited_mp(self):
        s=fixture();s.spaces['Cincinnati'].infantry['USA']=1;s.spaces['Falmouth'].pc='USA'
        path=tuple('Cincinnati' if i%2==0 else 'Falmouth' for i in range(8))
        p=prepare_division_move(s,G,'USA',64,'Cincinnati',1,sequence(*path))
        self.assertTrue(p.rail_bonus);self.assertEqual(p.movement_allowance,7)
        execute(s,p);self.assertEqual(s.spaces['Falmouth'].infantry['USA'],1)
        s=fixture();s.spaces['Cincinnati'].infantry['USA']=1;s.spaces['Falmouth'].pc='USA'
        path=tuple('Cincinnati' if i%2==0 else 'Falmouth' for i in range(9))
        with self.assertRaises(ValueError):prepare_division_move(s,G,'USA',64,'Cincinnati',1,sequence(*path))

    def test_neutral_rail_space_cannot_create_the_two_mp_bonus(self):
        s=fixture();s.spaces['Cincinnati'].infantry['USA']=1
        path=tuple('Cincinnati' if i%2==0 else 'Falmouth' for i in range(7))
        with self.assertRaises(ValueError):prepare_division_move(s,G,'USA',64,'Cincinnati',1,sequence(*path))

    def test_actual_state_control_changes_enemy_pc_entry_eligibility(self):
        s=fixture();s.spaces['Murfreesboro'].infantry['USA']=1;s.spaces['Murfreesboro'].pc='USA'
        with self.assertRaises(ValueError):
            prepare_division_move(s,G,'USA',64,'Murfreesboro',1,sequence('Murfreesboro','Nashville'))
        s.state_control['Tennessee']='USA'
        for n,t in s.spaces.items():
            if t.state=='Tennessee' and t.resource_value:
                t.resource_destroyed=True;s.destroyed_resources.append(n)
        p=prepare_division_move(s,G,'USA',64,'Murfreesboro',1,sequence('Murfreesboro','Nashville'))
        execute(s,p);self.assertEqual(s.spaces['Nashville'].infantry['USA'],1)
        self.assertEqual(s.spaces['Nashville'].control,'CSA')

    def test_neutral_border_enemy_pc_is_not_a_friendly_state(self):
        s=fixture();s.spaces['Jackson, OH'].infantry['USA']=1;s.spaces['Parkersburg'].pc='CSA'
        with self.assertRaises(ValueError):prepare_division_move(s,G,'USA',64,'Jackson, OH',1,sequence('Jackson, OH','Parkersburg'))
        s.state_control['West Virginia']='USA';s.border_first_control['West Virginia']='USA'
        #Keep a forward enemy PC as the permitted post-control occupied-space
        #exception; the unit check concerns5.42 state ownership, not a replay
        #of the earlier control transition.
        p=prepare_division_move(s,G,'USA',64,'Jackson, OH',1,sequence('Jackson, OH','Parkersburg'))
        self.assertEqual(p.infantry,1)

    def test_source_general_needs_actual_remaining_support_or_fort(self):
        s=fixture();general(s,'Burnside','Cincinnati');s.spaces['Cincinnati'].infantry['USA']=1
        before=s.to_dict()
        with self.assertRaises((RulesBlocked,ValueError)):
            prepare_division_move(s,G,'USA',64,'Cincinnati',1,sequence('Cincinnati','Washington, OH'))
        self.assertEqual(s.to_dict(),before)
        s.spaces['Cincinnati'].fort='USA';s.available_forts['USA']-=1
        p=prepare_division_move(s,G,'USA',64,'Cincinnati',1,sequence('Cincinnati','Washington, OH'))
        execute(s,p);self.assertEqual(s.generals['Burnside']['space'],'Cincinnati')
        self.assertEqual(s.spaces['Cincinnati'].infantry['USA'],0)

    def test_last_sp_army_detachment_pays_real_sw_and_returns_real_marker_generals(self):
        s=fixture();army(s,'Army of the Potomac','Cincinnati','USA',1,'McDowell')
        p=prepare_division_move(s,G,'USA',64,'Cincinnati',1,sequence('Cincinnati','Washington, OH'))
        execute(s,p)
        self.assertNotIn('Army of the Potomac',s.armies)
        self.assertEqual(s.sw['USA'],{'value':90,'direction':'-'})
        self.assertEqual(s.generals['McDowell']['status'],'returning')
        self.assertEqual(s.army_return_track[0]['name'],'Army of the Potomac')
        self.assertEqual(s.spaces['Washington, OH'].infantry['USA'],1)

    def test_arrival_at_friendly_army_does_not_cap_the_whole_space_at_fifteen(self):
        s=fixture(card=9);s.spaces['Falmouth'].pc='USA';s.spaces['Falmouth'].infantry['USA']=3
        army(s,'Army of the Potomac','Cincinnati','USA',15,'McDowell')
        p=prepare_division_move(s,G,'USA',9,'Falmouth',3,sequence('Falmouth','Cincinnati'))
        execute(s,p);self.assertEqual(s.spaces['Cincinnati'].infantry['USA'],18)
        self.assertEqual(s.armies['Army of the Potomac']['commander'],'McDowell')

    def test_enemy_fort_entry_bar_forbids_union_crossing_before_empty_fort_shortcut(self):
        s=fixture();s.spaces['Manassas'].infantry['USA']=1;s.spaces['Manassas'].pc='USA'
        s.spaces['Washington, DC'].fort='CSA';s.spaces['Washington, DC'].pc='CSA'
        s.available_forts['USA']+=1;s.available_forts['CSA']-=1
        p=prepare_division_move(s,G,'USA',64,'Manassas',1,sequence('Manassas','Washington, DC'))
        before=s.to_dict()
        with self.assertRaises(ValueError):execute(s,p)
        self.assertEqual(s.to_dict(),before)

    def test_empty_fort_land_entry_removes_counter_and_can_continue_without_crt(self):
        s=fixture();s.spaces['Washington, DC'].infantry['USA']=1
        s.spaces['Frederick'].pc='CSA';s.spaces['Frederick'].fort='CSA';s.available_forts['CSA']-=1
        p=prepare_division_move(s,G,'USA',64,'Washington, DC',1,sequence('Washington, DC','Frederick','Harpers Ferry'))
        old_rng=deepcopy(s.dice_rng_state)
        execute(s,p)
        self.assertIsNone(s.spaces['Frederick'].fort);self.assertEqual(s.spaces['Frederick'].control,'CSA')
        self.assertEqual(s.spaces['Harpers Ferry'].infantry['USA'],1)
        self.assertEqual(s.dice_rng_state,old_rng)
        self.assertEqual(s.sw,{'USA':{'value':103,'direction':'+'},'CSA':{'value':96,'direction':'-'}})

    def test_real_shared_interception_moves_whole_corps_and_division_battle_ends(self):
        s=intercept_fixture();p=prepare_division_move(s,G,'USA',64,'Frederick',1,sequence('Frederick','Harpers Ferry'))
        r=execute(s,p)
        self.assertIsNone(r.details['formation'])
        self.assertEqual(r.details['stopped'],'formation_eliminated')
        self.assertEqual(s.spaces['Harpers Ferry'].infantry['CSA'],4)
        self.assertEqual(s.spaces['Winchester, VA'].infantry['CSA'],0)
        self.assertEqual(s.generals['J. Johnston']['space'],'Harpers Ferry')
        self.assertEqual(s.total_infantry('USA'),0)
        self.assertEqual(len([x for x in s.logs if x.get('kind')=='battle']),1)

    def test_winning_two_to_one_division_still_stops_after_first_battle(self):
        s=fixture(card=2);s.spaces['Washington, DC'].infantry['USA']=2
        s.spaces['Frederick'].infantry['CSA']=1;s.spaces['Frederick'].pc='CSA'
        s.spaces['Harpers Ferry'].pc='CSA';s.dice_rng_state=dice(4,1)
        p=prepare_division_move(s,G,'USA',2,'Washington, DC',2,
                               sequence('Washington, DC','Frederick','Baltimore'))
        r=execute(s,p)
        self.assertEqual(r.details['stopped'],'battle_stop');self.assertEqual(r.details['movement_spent'],1)
        self.assertEqual(s.spaces['Frederick'].infantry,{'USA':2,'CSA':0})
        self.assertEqual(s.spaces['Baltimore'].infantry['USA'],0)
        self.assertEqual(s.spaces['Frederick'].control,'CSA')
        battles=[x for x in s.logs if x.get('kind')=='battle']
        self.assertEqual(len(battles),1);self.assertEqual(battles[0]['winner'],'USA')
        self.assertEqual(battles[0]['details']['rolls'],[{'purpose':'battle','attacker_die':4,'defender_die':1}])

    def test_preexisting_enemy_garrison_cannot_be_sixth_rail_entry(self):
        s,path=late_rail_fixture(6)
        #Unlike an interception triggered by a legal empty entry announcement,
        #this garrison is already visible before the move is planned.
        s.spaces['Harpers Ferry'].infantry['CSA']=1
        before=s.to_dict()
        with self.assertRaises(ValueError):
            prepare_division_move(s,G,'USA',64,path[0],1,sequence(*path))
        self.assertEqual(s.to_dict(),before)

    def check_late_interception(self,length):
        s,path=late_rail_fixture(length)
        p=prepare_division_move(s,G,'USA',64,path[0],1,sequence(*path))
        self.assertTrue(p.rail_bonus)
        r=execute(s,p)
        responses=[x for x in r.details['entries'] if x.get('kind')=='response']
        intercepted=[x for x in responses if x['details'].get('battle_context',{}).get('intercepted')]
        self.assertTrue(intercepted)
        self.assertTrue(all(x['to']=='Harpers Ferry' for x in intercepted))
        self.assertEqual(r.details['movement_spent'],length)
        self.assertEqual(r.details['stopped'],'formation_eliminated')
        self.assertEqual(s.spaces['Harpers Ferry'].infantry,{'USA':0,'CSA':4})
        self.assertEqual(s.spaces['Winchester, VA'].infantry['CSA'],0)
        self.assertEqual(s.generals['J. Johnston']['space'],'Harpers Ferry')
        self.assertEqual(len([x for x in s.logs if x.get('kind')=='battle']),1)
        self.assertEqual(s.deck.discard,[64]);self.assertEqual(s.normal_round,{'USA':1,'CSA':0})
        OBSERVATIONS[f'rail_mp{length}_interception']={'route':path,'paid_cards':list(s.deck.discard),
            'movement_spent':length,'post_state_hash':s.canonical_hash(),
            'scope':'Executed source interpretation: legal empty entry announcement still exposes mandatory5.81 interception; no independent designer ruling on5.92 interaction found'}

    def test_sixth_friendly_rail_entry_retains_real_interception_and_immediate_battle(self):
        self.check_late_interception(6)

    def test_seventh_friendly_rail_entry_retains_real_interception_and_immediate_battle(self):
        self.check_late_interception(7)

    def test_actual_empty_haversacks_cancels_division_at_activation(self):
        s=fixture('CSA');s.spaces['Richmond'].infantry['CSA']=1
        army(s,'Army of the Potomac','Hanover','USA',1)
        s.spaces['Urbanna'].pc='USA'
        s.deck.draw_pile.remove(1);s.hands['USA'].append(1)
        p=prepare_division_move(s,G,'CSA',64,'Richmond',1,sequence('Richmond','Hanover'))
        old_rng=deepcopy(s.dice_rng_state);r=execute(s,p)
        self.assertEqual(r.details['stopped'],'response_cancelled')
        self.assertEqual(s.spaces['Richmond'].infantry['CSA'],1)
        self.assertEqual(s.spaces['Hanover'].infantry['USA'],1)
        self.assertEqual(set(s.deck.discard),{1,64})
        self.assertEqual(s.normal_round,{'USA':0,'CSA':1})
        self.assertEqual(s.dice_rng_state,old_rng)

    def test_unknown_after_real_successful_interception_rolls_back_cards_board_logs_rng(self):
        s=intercept_fixture();p=prepare_division_move(s,G,'USA',64,'Frederick',1,sequence('Frederick','Harpers Ferry'))
        services=RulesServices(s,G,local_connectivity_complete=True);bridge=services.enable_responses();observed=[]
        def incomplete(w,f,a,b,e,c):
            before=deepcopy(w.dice_rng_state);rr=bridge(w,f,a,b,e,c)
            if rr.get('battle_context',{}).get('intercepted'):
                observed.append(w.dice_rng_state!=before)
                raise RulesBlocked('Independent injected unknown after the actual successful interception',subsystem='independent_aftermath')
            return rr
        old=s.to_dict()
        with self.assertRaises(RulesBlocked):
            play_prepared_division_move(TurnDriver(s),G,p,services.supply,crossing=services.crossing,
                                       response=incomplete,battle=services.battle)
        self.assertEqual(observed,[True]);self.assertEqual(s.to_dict(),old)

    def test_missing_response_does_not_spend_real_oc_or_move_division(self):
        s=fixture();s.spaces['Cincinnati'].infantry['USA']=1
        p=prepare_division_move(s,G,'USA',64,'Cincinnati',1,sequence('Cincinnati','Washington, OH'));old=s.to_dict()
        with self.assertRaises(RulesBlocked):play_prepared_division_move(TurnDriver(s),G,p)
        self.assertEqual(s.to_dict(),old)


def main():
    run=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(IndependentLiveDivision))
    result={'passed':run.wasSuccessful(),'methods':run.testsRun,'failures':len(run.failures),'errors':len(run.errors),
        'source_hashes':{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in
            ('src/simulation/division_live.py','src/simulation/military.py','src/simulation/response_policy.py',
             'src/simulation/responses.py','src/simulation/battle.py','src/simulation/services.py',
             'research/pass13_division_live_review.py')},
        'seeds':{'initial_world':713,'illustrative_interception_and_crt_dice':2,'illustrative_winning_crt_dice':25},
        'observations':OBSERVATIONS,
        'scope':'Independent constructed Division actions and actual service integration; no complete game, strength or physical-play result'}
    (ROOT/'evidence/pass13/division_live_review.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    if not run.wasSuccessful():sys.exit(1)


if __name__=='__main__':main()
