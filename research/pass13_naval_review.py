"""Independent GMT2024 naval contracts; no complete game or strength result."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import argparse
import importlib.util
import json
import random
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.naval_actions import prepare_naval_move,play_prepared_naval_move
from src.simulation.turns import TurnDriver
from src.simulation.runner import attach_known_map_properties
from src.simulation.responses import MoveWindow,response_options,apply_response

G=MapGraph.load()
GUARDS={
    'Mobile':'Fort Morgan','New Orleans':'Forts St. Philip/Jackson',
    'Pensacola':'Fort Pickens','Columbus, GA':'Fort Gadson','Savannah':'Fort Pulaski',
    'Charleston, SC':'Fort Sumter','Wilmington, NC':'Fort Fisher','Norfolk':'Fort Monroe'}


def board():
    s=new_1861_state(713)
    attach_known_map_properties(s,G)
    return s


def uncluttered():
    s=board()
    for v in s.spaces.values():v.fort=None;v.naval_weapons.clear()
    s.available_forts={'USA':12,'CSA':6}
    for f in GUARDS.values():s.spaces[f].pc='USA'
    return s


def csa_forts(s,*names):
    for n in names:
        s.spaces[n].fort='CSA';s.available_forts['CSA']-=1


def selected_die(value):
    #Only a fixed illustrative RNG stream, never a search for favorable game
    #outcomes or an input made available to a decision policy.
    for seed in range(1000):
        r=random.Random(seed)
        if r.randint(1,6)==value:return random.Random(seed).getstate()
    raise AssertionError('Missing fixed d6 fixture')


def held(s,side,number):
    s.deck.draw_pile.remove(number);s.hands[side].append(number)
    s.phase='strategy';s.current_side=side


def decline(w,f,a,b,e,c):
    #Declared legal human choice in an isolated component contract. This is
    #not a tactical bot policy or proof that no opposing reaction is possible.
    return {'implemented':True,'source_sections':('4.25','5.81','7.2'),
            'evidence':'Declared owner declines optional response in this constructed contract'}


def cavalry_rank_fixture():
    s=board();held(s,'USA',12)
    for name in ('Burnside','Sherman','Pleasonton'):
        s.generals[name].update(status='map',space='Washington, DC',revealed=True)
        s.spaces['Washington, DC'].generals.append(name)
    s.spaces['Washington, DC'].infantry['USA']-=1
    s.spaces['Washington, DC'].cavalry.append('Pleasonton')
    s.cavalry['Pleasonton']={'side':'USA','space':'Washington, DC','general':'Pleasonton','sp':1}
    s.armies['Army of the Potomac']['subordinates']=['Burnside','Sherman','Pleasonton']
    s.armies['Army of the Potomac']['cavalry']=['Pleasonton']
    s.validate()
    return s


class IndependentNavalContracts(unittest.TestCase):
    def test_actual_port_inventory_is_exactly64(self):
        s=board();r=NavalResolver(s,G)
        actual={n for n,v in G.nodes.items() if v['properties']['port']}
        self.assertEqual(len(actual),64)
        self.assertEqual(set(r.port_stations),actual)
        self.assertTrue(r.complete_port_inventory)

    def test_opening_river_denials_from_printed_page28(self):
        r=NavalResolver(board(),G)
        for n in ('New Madrid','Memphis','Vicksburg','Yazoo City','Little Rock','Alexandria','Nashville','Pittsburg Landing'):
            self.assertIs(r.naval_control(n),False,n)
        for n in ('Cairo','Cincinnati','Wheeling','Vincennes'):
            self.assertIs(r.naval_control(n),True,n)

    def test_single_vicksburg_blocker_permits_csa_crossing_at_itself(self):
        s=uncluttered();csa_forts(s,'Vicksburg')
        r=NavalResolver(s,G)
        self.assertIs(r.naval_control('Vicksburg'),False)
        self.assertIs(r.naval_control('Memphis'),True)
        self.assertIs(r.naval_control('Port Hudson'),True)
        e=next(x for x in G.edges if {x['a'],x['b']}=={'Vicksburg','Monroe'} and 'rail'in x['modes'])
        self.assertIs(r.crossing_allowed('CSA','Vicksburg','Monroe',e),True)

    def test_printed_paducah_fort_cuts_tennessee_but_not_cumberland(self):
        s=uncluttered();csa_forts(s,'Paducah');r=NavalResolver(s,G)
        for n in ('Pittsburg Landing','Tuscumbia','Decatur, AL'):self.assertIs(r.naval_control(n),False,n)
        for n in ('Dover, TN','Clarksville, TN','Nashville'):self.assertIs(r.naval_control(n),True,n)
        self.assertIs(r.river_control('Dover, TN','T'),False)
        self.assertIs(r.river_control('Dover, TN','C'),True)

    def test_printed_dover_fort_cuts_both_rivers(self):
        s=uncluttered();csa_forts(s,'Dover, TN');r=NavalResolver(s,G)
        for n in ('Dover, TN','Clarksville, TN','Nashville','Pittsburg Landing','Tuscumbia','Decatur, AL'):
            self.assertIs(r.naval_control(n),False,n)

    def test_printed_columbus_vicksburg_bracket_cuts_arkansas_and_yazoo(self):
        s=uncluttered();csa_forts(s,'Columbus, KY','Vicksburg');r=NavalResolver(s,G)
        for n in ('Columbus, KY','New Madrid','Memphis','Yazoo City','Arkansas Post','Little Rock'):
            self.assertIs(r.naval_control(n),False,n)
        self.assertIs(r.naval_control('Alexandria'),True)

    def test_printed_port_hudson_variant_also_cuts_all_red_ports(self):
        s=uncluttered();csa_forts(s,'Columbus, KY','Port Hudson');r=NavalResolver(s,G)
        for n in ('Alexandria','Grand Ecore','Shreveport'):self.assertIs(r.naval_control(n),False,n)

    def test_printed_st_louis_vincennes_louisville_bracket(self):
        s=uncluttered();s.spaces['Forts St. Philip/Jackson'].pc='CSA'
        csa_forts(s,'St. Louis','Vincennes','Louisville');r=NavalResolver(s,G)
        self.assertIs(r.naval_control('Cairo'),False)
        self.assertIs(r.naval_control('Paducah'),False)
        self.assertIs(r.naval_control('Wheeling'),True)

    def test_all_eight_coastal_guard_associations_and_physical_pc(self):
        for port,fort in GUARDS.items():
            s=board()
            #FortPickens/Monroe beginUnion-controlled; deliberately set the
            #shared table's defending CSA PC, with no gratuitous naval effect
            #from merely putting a Union SP on that still-CSA marker.
            s.spaces[fort].pc='CSA';s.spaces[fort].infantry['USA']=1;s.spaces[fort].infantry['CSA']=0
            self.assertIs(NavalResolver(s,G).naval_control(port),False,port)
            s.spaces[fort].pc='USA'
            self.assertIs(NavalResolver(s,G).naval_control(port),True,port)

    def test_potomac_fort_requires_actual_guns_both_origin_and_destination(self):
        s=uncluttered();csa_forts(s,'Acquia Creek')
        s.spaces['Washington, DC'].pc='USA'
        r=NavalResolver(s,G)
        for a,b in (('Washington, DC','Annapolis'),('Annapolis','Washington, DC')):
            route=r.assess_route('USA',a,b,allow_run_guns=True)
            self.assertEqual(route.status,'allowed')
            self.assertEqual(route.running_guns,('Acquia Creek',))
        self.assertEqual(r.assess_route('USA','Washington, DC','Annapolis',purpose='strategic').status,'blocked')

    def test_dover_route_uses_two_actual_rivers_via_ohio(self):
        s=uncluttered();s.spaces['Nashville'].pc='USA';r=NavalResolver(s,G)
        route=r.assess_route('USA','Nashville','Pittsburg Landing')
        self.assertEqual(route.status,'allowed')
        self.assertEqual(route.path.count('Dover, TN'),2)
        self.assertIn('Paducah',route.path)
        csa_forts(s,'Dover, TN')
        self.assertEqual(NavalResolver(s,G).assess_route('USA','Nashville','Pittsburg Landing',allow_run_guns=True).status,'unknown')

    def test_army_with_unranked_cavalry_can_detach_an_eligible_regular_naval_general(self):
        s=cavalry_rank_fixture()
        #ExistingMcDowellcommands;BurnsideP6isrequiredsecond;ShermanP5mayleave.
        p=prepare_naval_move(s,G,'USA',12,'Washington, DC','Annapolis',1,general='Sherman')
        self.assertEqual(p.general,'Sherman')

    def test_real_gun_faces_with_actual_torpedo_and_foote_bonuses(self):
        for card,torpedo,expected_faces in ((12,False,3),(12,True,2),(57,False,5),(57,True,4)):
            successes=0
            for die in range(1,7):
                s=board();held(s,'USA',card)
                if torpedo:s.spaces['Dover, TN'].naval_weapons={'torpedo':'CSA'}
                s.dice_rng_state=selected_die(die)
                p=prepare_naval_move(s,G,'USA',card,'Cairo','Clarksville, TN',1,use='EC' if card==57 else 'OC')
                r=play_prepared_naval_move(TurnDriver(s),G,p,response=decline)
                succeeded=r.details['rolls'][0]['succeeded'];successes+=succeeded
                self.assertEqual(s.spaces['Clarksville, TN'].infantry['USA'],int(succeeded))
                self.assertEqual(s.normal_round['USA'],1)
            self.assertEqual(successes,expected_faces,(card,torpedo))

    def test_severe_storms_is_paid_removed_and_uses_no_navigation_roll(self):
        s=board();held(s,'USA',12);s.deck.draw_pile.remove(112);s.hands['CSA'].append(112)
        old_rng=deepcopy(s.dice_rng_state);old_sp=s.total_infantry('USA')
        def storm(w,f,a,b,e,c):
            window=MoveWindow(c['move_id'],'USA','activation','naval',12,'OC',origin=a,destination=b,attacker_formation=f)
            option=next(x for x in response_options(w.public_view('CSA'),'CSA',window) if x.card_number==112)
            out=apply_response(TurnDriver(w),'CSA',option,window)
            return {'implemented':True,'source_sections':('4.25','Strategy card112'),'cancelled':out.cancelled}
        p=prepare_naval_move(s,G,'USA',12,'Cairo','Clarksville, TN',1)
        play_prepared_naval_move(TurnDriver(s),G,p,response=storm)
        self.assertEqual(s.total_infantry('USA'),old_sp);self.assertEqual(s.dice_rng_state,old_rng)
        self.assertIn(12,s.deck.discard);self.assertIn(112,s.deck.removed)
        self.assertEqual(s.normal_round,{'USA':1,'CSA':0})

    def test_unknown_reaction_after_actual_gun_roll_rolls_back_rng_and_payment(self):
        s=board();held(s,'USA',12);s.dice_rng_state=selected_die(6)
        p=prepare_naval_move(s,G,'USA',12,'Cairo','Clarksville, TN',1)
        before=s.to_dict()
        def missing(w,f,a,b,e,c):
            if c['window']=='entry':raise RulesBlocked('Independent deliberately missing entry choice',subsystem='independent_fixture')
            return decline(w,f,a,b,e,c)
        with self.assertRaises(RulesBlocked):play_prepared_naval_move(TurnDriver(s),G,p,response=missing)
        self.assertEqual(s.to_dict(),before)

    def test_unconverted_union_coastal_occupation_cannot_originate_naval_move(self):
        s=board();held(s,'USA',12)
        s.spaces['Fort Fisher'].infantry['USA']=1
        with self.assertRaises(ValueError):prepare_naval_move(s,G,'USA',12,'Fort Fisher','Annapolis',1)
        self.assertIs(s.spaces['Fort Fisher'].pc,None)

    def test_navigation_choice_does_not_depend_on_opposing_hand_or_future_deck(self):
        a=board();b=a.clone()
        b.deck.draw_pile.reverse()
        b.deck.draw_one('CSA')
        x=NavalResolver(a,G).assess_route('USA','Cairo','Clarksville, TN',allow_run_guns=True)
        y=NavalResolver(b,G).assess_route('USA','Cairo','Clarksville, TN',allow_run_guns=True)
        self.assertEqual(x,y)

    def test_primary_qa_pittsburgh_head_fort_and_louisville_cut_ohio_pressure(self):
        #OfficialQ&A3/2017 explicitly uses Pittsburgh, PA as its example of
        #nonnavigable pressure continuation. A second blocker at Louisville
        #isolates the stretch; removing Pittsburgh's fort reopens the north.
        s=board()
        s.spaces['Philadelphia'].infantry['USA']+=s.spaces['Pittsburgh'].infantry['USA']
        s.spaces['Pittsburgh'].infantry['USA']=0
        for name in ('Pittsburgh','Louisville'):
            s.spaces[name].pc='CSA'
        csa_forts(s,'Pittsburgh','Louisville');s.validate()
        r=NavalResolver(s,G)
        for name in ('Wheeling','Parkersburg','Cincinnati'):
            self.assertIs(r.naval_control(name),False,name)
        s.spaces['Pittsburgh'].fort=None;s.available_forts['CSA']+=1
        r=NavalResolver(s,G)
        self.assertIs(r.naval_control('Wheeling'),True)
        self.assertIs(r.naval_control('Parkersburg'),True)

    def test_visually_sourced_lafayette_head_and_vincennes_bracket_terre_haute(self):
        #The immutable2014bitmap shows the thin Wabash continuation through
        #LaFayette north of navigableTerreHaute. It receives the general
        #nonnavigable-pressure ruling, not an invented navigable port symbol.
        s=board()
        for name in ('La Fayette','Vincennes'):s.spaces[name].pc='CSA'
        csa_forts(s,'La Fayette','Vincennes');s.validate()
        self.assertIs(NavalResolver(s,G).naval_control('Terre Haute'),False)
        s.spaces['La Fayette'].fort=None;s.available_forts['CSA']+=1
        self.assertIs(NavalResolver(s,G).naval_control('Terre Haute'),True)

    def test_pressure_heads_do_not_create_two_new_naval_ports_or_navigation(self):
        s=uncluttered();r=NavalResolver(s,G)
        self.assertEqual(len(r.port_stations),64)
        for name,other in (('Pittsburgh','Wheeling'),('La Fayette','Terre Haute')):
            self.assertFalse(G.nodes[name]['properties']['port'])
            self.assertNotIn(name,r.port_stations)
            self.assertIsNone(r.naval_control(name))
            self.assertEqual(r.assess_route('USA',name,other).status,'unknown')
        route=r.assess_route('USA','Terre Haute','Wheeling')
        self.assertEqual(route.status,'allowed')
        self.assertNotIn('Pittsburgh',route.stations)
        self.assertNotIn('La Fayette',route.stations)

    def test_682_initial_upriver_destination_denied_but_transit_to_guard_permitted(self):
        #2024p29 6.82 gives no upriver exemption for a naval destination.
        #6.22 still allows ordinary port transit while attacking the coastal
        #fort itself. These distinct endpoints need distinct expected answers.
        s=board();r=NavalResolver(s,G);rng=deepcopy(s.dice_rng_state)
        denied=r.assess_route('USA','St. Louis','New Orleans',allow_run_guns=True)
        self.assertEqual(denied.status,'blocked');self.assertIn('6.82',denied.reason)
        attack=r.assess_route('USA','St. Louis','Forts St. Philip/Jackson',allow_run_guns=True)
        self.assertEqual(attack.status,'allowed')
        self.assertIn('New Orleans',attack.path[:-1])
        self.assertEqual(attack.running_guns,('Columbus, KY',))
        self.assertEqual(s.dice_rng_state,rng)

    def test_682_occupation_of_guard_does_not_substitute_for_its_pc_conversion(self):
        s=board();s.spaces['St. Louis'].infantry['USA']-=1
        guard=s.spaces['Forts St. Philip/Jackson'];guard.infantry['USA']=1
        self.assertEqual(guard.control,'CSA');s.validate()
        self.assertEqual(NavalResolver(s,G).assess_route('USA','St. Louis','New Orleans',allow_run_guns=True).status,'blocked')
        guard.pc='USA'
        admitted=NavalResolver(s,G).assess_route('USA','St. Louis','New Orleans',allow_run_guns=True)
        self.assertEqual(admitted.status,'allowed')

    def test_682_destination_gate_covers_strategic_and_retreat_without_blocking_legal_loc(self):
        s=board();s.spaces['Columbus, KY'].fort=None;s.available_forts['CSA']+=1
        s.spaces['New Orleans'].pc='USA'
        s.spaces['New Orleans'].resource_destroyed=True;s.destroyed_resources.append('New Orleans')
        r=NavalResolver(s,G)
        for purpose in ('strategic','retreat'):
            result=r.assess_route('USA','St. Louis','New Orleans',purpose=purpose)
            self.assertEqual(result.status,'blocked',purpose);self.assertIn('6.82',result.reason)
        self.assertEqual(r.assess_route('USA','St. Louis','New Orleans',purpose='loc').status,'allowed')
        s.spaces['Forts St. Philip/Jackson'].pc='USA';r=NavalResolver(s,G)
        for purpose in ('strategic','retreat'):
            self.assertEqual(r.assess_route('USA','St. Louis','New Orleans',purpose=purpose).status,'allowed',purpose)

    def test_682_all_eight_guarded_destinations_require_actual_fort_control(self):
        for port,fort in GUARDS.items():
            s=board();s.spaces[fort].pc='CSA';r=NavalResolver(s,G)
            result=r.assess_route('USA','Annapolis',port,allow_run_guns=True)
            self.assertEqual(result.status,'blocked',port);self.assertIn('6.82',result.reason)
            s.spaces[fort].pc='USA';r=NavalResolver(s,G)
            self.assertEqual(r.assess_route('USA','Annapolis',port,allow_run_guns=True).status,'allowed',port)

    def test_682_prepared_paid_naval_action_rejects_guarded_destination_before_payment(self):
        s=board();held(s,'USA',12);before=s.to_dict()
        with self.assertRaises(ValueError) as exc:
            prepare_naval_move(s,G,'USA',12,'St. Louis','New Orleans',1)
        self.assertIn('6.82',str(exc.exception));self.assertEqual(s.to_dict(),before)
        #The same actual hand/source can still prepare the legal guard assault.
        p=prepare_naval_move(s,G,'USA',12,'St. Louis','Forts St. Philip/Jackson',1)
        self.assertEqual(p.route.status,'allowed');self.assertEqual(s.to_dict(),before)


def before_witness():
    frozen=ROOT/'evidence/pass13/naval_review_actions_before.py'
    spec=importlib.util.spec_from_file_location('src.simulation._naval_review_frozen',frozen)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    s=cavalry_rank_fixture();result={'source_sha256':sha256(frozen.read_bytes()).hexdigest(),
        'state_sha256':s.canonical_hash(),'fixture':'ActualArmyMcDowell withBurnsideP6/ShermanP5/PleasontonPNone; detach1inf+ShermanWAtoAnnapolis with12OC3',
        'expected':'Prepared legal naval move; commander and requiredsecond remain',
        'scope':'One independent constructed source defect witness, not a game'}
    try:
        module.prepare_naval_move(s,G,'USA',12,'Washington, DC','Annapolis',1,general='Sherman')
        result.update(reproduced=False,observed='No exception')
    except Exception as exc:
        result.update(reproduced=isinstance(exc,TypeError),observed=type(exc).__name__+': '+str(exc))
    return result


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--before',action='store_true');args=parser.parse_args()
    if args.before:
        result=before_witness();out=ROOT/'evidence/pass13/naval_review_before.json'
    else:
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(IndependentNavalContracts)
        run=unittest.TextTestRunner(verbosity=2).run(suite)
        result={'passed':run.wasSuccessful(),'methods':run.testsRun,'failures':len(run.failures),'errors':len(run.errors),
            'source_hashes':{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in
                ('src/simulation/naval.py','src/simulation/naval_actions.py','data/simulation/naval_network.json',
                 'research/pass13_naval_review.py')},
            'new_unique_cases':{'headwater_methods':3,'guard_destination_methods':5,
                                'names':[n for n in unittest.defaultTestLoader.getTestCaseNames(IndependentNavalContracts)
                                         if n.startswith('test_682_') or n.startswith('test_primary_qa_') or
                                         n.startswith('test_visually_sourced_') or n.startswith('test_pressure_heads_')]},
            'scope':'Independent bounded source cases including24gun-face executions;8new unique methods coverpressureheadwaterandguardeddestinationcorrections; no complete game, fullmapcertification or strength result'}
        out=ROOT/'evidence/pass13/naval_review.json'
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    if not result.get('passed',result.get('reproduced',False)):sys.exit(1)


if __name__=='__main__':main()
