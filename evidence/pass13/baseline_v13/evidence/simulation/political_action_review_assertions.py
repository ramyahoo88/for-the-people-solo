"""Independent exact-OC political-action review on actual WorldState fixtures.

Constructed positions and selected actions only; no full history, bot game or
complete candidate generator. Uses actual map/LOC where a LOC is required.
"""
from pathlib import Path
from hashlib import sha256
import json,unittest,io
ROOT=Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0,str(ROOT))
from src.simulation.state import new_1861_state,RulesBlocked
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver,SupplyResult
from src.simulation.turns import TurnDriver
from src.simulation.political_action import prepare_political_oc,play_prepared_political_oc,play_political_oc

CODE='809d5b412f538eceda12dd4c180338a16cdffbf45a2c180d948d2721497e16d7'

def position(*,acting='USA',scenario='1861'):
    s=new_1861_state(425,scenario=scenario)
    usa=(12,15,17,39) if acting=='USA' else (12,9,17,39)
    csa=(9,10,18,32) if acting=='USA' else (15,10,18,32)
    dealt=set(usa+csa);s.deck.draw_pile=[n for n in s.deck.draw_pile if n not in dealt]
    s.deck.hands={'USA':list(usa),'CSA':list(csa)};s.deck.draws=8;s.phase='initiative'
    d=TurnDriver(s);d.choose_first('USA')
    if acting=='CSA':d.play_normal('USA',39,'DISCARD')
    s.validate();return s,d

def transfer(s,side,a,b,n=1):
    s.spaces[a].infantry[side]-=n;s.spaces[b].infantry[side]+=n

def relocate_general(s,g,dest):
    old=s.generals[g]['space'];s.spaces[old].generals.remove(g);s.spaces[dest].generals.append(g);s.generals[g]['space']=dest

def chain_position():
    s,d=position()
    for name,x in s.spaces.items():
        if x.state=='Kentucky':x.pc='CSA'
    for n in ['Falmouth','Lexington, KY','Somerset','Knoxville']:
        transfer(s,'USA','Washington, DC',n)
    s.validate();return s,d

def nashville_position(*,scenario='1861'):
    s,d=position(scenario=scenario)
    transfer(s,'CSA','Nashville','Memphis');relocate_general(s,'A. Johnston','Memphis')
    transfer(s,'USA','Cincinnati','Nashville');s.spaces['Richmond'].resource_value=12
    s.validate();return s,d

class PoliticalReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.graph=MapGraph.load()
    def loc(self,s,side,name):return SupplyResolver(s,self.graph).loc(side,name)
    def resources(self,s,name):return self.graph.nodes[name]['properties']['resource_value']
    def atomic(self,s,call,expected=(RulesBlocked,ValueError)):
        before=s.canonical_hash()
        with self.assertRaises(expected) as caught:call()
        self.assertEqual(before,s.canonical_hash());return caught.exception

    def test_three_sequential_placements_are_paid_and_do_not_convert_fourth(self):
        s,d=chain_position();before_totals=(s.total_infantry('USA'),s.total_infantry('CSA'))
        self.assertEqual(self.loc(s,'USA','Lexington, KY').status,'unknown')
        self.assertEqual(self.loc(s,'USA','Somerset').status,'unknown')
        calls=[]
        def loc(work,side,n):
            result=self.loc(work,side,n);calls.append((n,work.control_of('Falmouth'),work.control_of('Lexington, KY'),result.status));return result
        pile=s.deck.draw_pile[:];other_hand=s.hands['CSA'][:];before_sw=json.loads(json.dumps(s.sw))
        r=play_political_oc(d,'USA',12,['Falmouth','Lexington, KY','Somerset'],loc)
        self.assertEqual([x[0] for x in calls],['Falmouth','Lexington, KY','Somerset'])
        self.assertEqual(calls[1][1],'USA');self.assertEqual(calls[2][2],'USA')
        self.assertTrue(all(x[3]=='supplied' for x in calls))
        self.assertEqual(s.control_of('Knoxville'),'CSA');self.assertEqual(s.spaces['Knoxville'].infantry['USA'],1)
        self.assertEqual(s.deck.discard,[12]);self.assertNotIn(12,s.hands['USA'])
        self.assertEqual(s.hands['CSA'],other_hand);self.assertEqual(s.deck.draw_pile,pile)
        self.assertEqual(s.deck.draws,8);self.assertEqual(s.normal_round['USA'],1)
        self.assertEqual(s.sw,before_sw);self.assertEqual((s.total_infantry('USA'),s.total_infantry('CSA')),before_totals)
        self.assertEqual(r.details['targets'],['Falmouth','Lexington, KY','Somerset'])

    def test_last_unknown_eligibility_rolls_back_the_two_valid_prefixes(self):
        s,d=chain_position();seen=[]
        def loc(work,side,n):
            seen.append(n)
            if n=='Somerset':return SupplyResult('unknown',(),None,'Unresolved third target')
            return self.loc(work,side,n)
        err=self.atomic(s,lambda:play_political_oc(d,'USA',12,['Falmouth','Lexington, KY','Somerset'],loc))
        self.assertEqual(err.subsystem,'supply');self.assertEqual(seen,['Falmouth','Lexington, KY','Somerset'])
        self.assertEqual(s.control_of('Falmouth'),'CSA');self.assertIn(12,s.hands['USA'])

    def test_neutral_border_exception_and_weapon_removal_without_LOC(self):
        s,d=position();s.spaces['Paducah'].naval_weapons={'ironclad':'CSA','torpedoes':'CSA','Hunley':'CSA'}
        # A previously removed CSA marker can leave weapons in a neutral border
        # port. This is a constructed position, not a preceding event trace.
        def forbidden(*_):raise AssertionError('No infantry LOC is required for a genuinely neutral Border space')
        r=play_political_oc(d,'USA',12,['Paducah','Falmouth','Lexington, KY'],forbidden)
        self.assertEqual(s.spaces['Paducah'].naval_weapons,{})
        self.assertEqual(len(r.details['weapons_removed']),3)
        self.assertEqual(r.details['supply_checks'],[]);self.assertEqual(s.sw['USA']['value'],100)

    def test_actual_nashville_five_SW_and_fortune_with_real_one_OC(self):
        s,d=nashville_position();r=play_political_oc(d,'USA',15,['Nashville'],self.loc,resource_values=self.resources)
        self.assertEqual(s.sw,{'USA':{'value':107,'direction':'+'},'CSA':{'value':92,'direction':'-'}})
        self.assertEqual(r.details['resources_destroyed'],[{'space':'Nashville','value':5}])
        self.assertEqual(s.spaces['Nashville'].control,'USA');self.assertTrue(s.spaces['Nashville'].resource_destroyed)
        self.assertEqual(s.destroyed_resources.count('Nashville'),1);self.assertEqual(s.deck.discard,[15])

    def test_a_destroyed_resource_never_pays_again(self):
        s,d=nashville_position();s.spaces['Nashville'].resource_destroyed=True;s.destroyed_resources=['Nashville']
        old=json.loads(json.dumps(s.sw));r=play_political_oc(d,'USA',15,['Nashville'],self.loc,resource_values=self.resources)
        self.assertEqual(s.sw,old);self.assertEqual(r.details['resources_destroyed'],[])

    def test_fisher_coastal_capture_uses_PC_not_occupation_and_only_one_card(self):
        s,d=position();transfer(s,'USA','Cincinnati','Fort Fisher');transfer(s,'USA','Columbus, OH','Fort Pulaski');s.validate()
        self.assertEqual(s.control_of('Fort Fisher'),'CSA')
        play_political_oc(d,'USA',15,['Fort Fisher'],self.loc)
        self.assertEqual(s.control_of('Fort Fisher'),'USA');self.assertEqual(s.control_of('Fort Pulaski'),'CSA')
        self.assertEqual(s.sw,{'USA':{'value':103,'direction':'+'},'CSA':{'value':96,'direction':'-'}})
        self.assertEqual(s.deck.discard,[15]);self.assertEqual(s.normal_round['USA'],1)

    def test_reaching_WV_threshold_waits_for_actual_political_state_phase(self):
        s,d=position();s.spaces['Weston'].pc='USA'
        play_political_oc(d,'USA',12,['Wheeling','Grafton','Charleston, WV'])
        self.assertEqual(sum(s.control_of(n)=='USA' for n in ['Weston','Wheeling','Grafton','Charleston, WV']),4)
        self.assertIsNone(s.state_control['West Virginia']);self.assertEqual(s.sw['USA'],{'value':100,'direction':'-'})

    def test_CSA_native_resource_recovery_keeps_destruction_and_pays_no_SW(self):
        s,d=position(acting='CSA');s.spaces['Nashville'].pc='USA'
        s.spaces['Nashville'].resource_destroyed=True;s.destroyed_resources=['Nashville']
        old=json.loads(json.dumps(s.sw));play_political_oc(d,'CSA',15,['Nashville'],self.loc)
        self.assertIsNone(s.spaces['Nashville'].pc);self.assertEqual(s.control_of('Nashville'),'CSA')
        self.assertTrue(s.spaces['Nashville'].resource_destroyed);self.assertEqual(s.sw,old)
        self.assertEqual(s.deck.discard,[39,15])

    def test_CSA_coastal_recapture_stops_without_free_capture_or_SW(self):
        s,d=position(acting='CSA');transfer(s,'USA','Fort Monroe','Norfolk')
        relocate_general(s,'Butler','Norfolk');transfer(s,'CSA','Manassas','Fort Monroe');s.validate()
        err=self.atomic(s,lambda:play_political_oc(d,'CSA',15,['Fort Monroe'],self.loc))
        self.assertEqual(err.subsystem,'coastal_recapture');self.assertEqual(s.control_of('Fort Monroe'),'USA')
        self.assertIn(15,s.hands['CSA'])

    def test_unordered_inputs_are_rejected_without_reserving_a_card(self):
        s,d=position()
        for value in [{'Falmouth','Lexington, KY','Somerset'},dict.fromkeys(['Falmouth','Lexington, KY','Somerset'])]:
            self.atomic(s,lambda value=value:prepare_political_oc(s,'USA',12,value),expected=ValueError)

    def test_target_port_resource_and_only_its_empty_fort_apply_real_SW(self):
        s,d=position();transfer(s,'USA','Columbus, OH','Columbus, GA');transfer(s,'USA','Pittsburgh','Fort Fisher')
        # Exact actual graph route; its intermediate resource losses happened
        # earlier in this constructed position and are not awarded by this OC.
        route=('Cincinnati','Falmouth','Lexington, KY','Somerset','Clinton','Knoxville',
               'Cleveland, TN','Dalton','Kingston, GA','Atlanta','Barnesville','Macon','Columbus, GA')
        for a,b in zip(route,route[1:]):
            self.assertTrue(any(other==b for other,_ in self.graph.structural_neighbors(a,mode='land',turn=s.turn)))
        for n in route[:-1]:
            space=s.spaces[n];space.pc='USA';value=self.resources(s,n);space.resource_value=value
            if value:space.resource_destroyed=True;s.destroyed_resources.append(n)
        s.spaces['Fort Gadson'].naval_weapons={'ironclad':'CSA'};s.validate()
        self.assertEqual(self.loc(s,'USA','Columbus, GA').status,'supplied')
        r=play_political_oc(d,'USA',15,['Columbus, GA'],self.loc,resource_values=self.resources)
        self.assertEqual(s.control_of('Columbus, GA'),'USA');self.assertEqual(s.control_of('Fort Gadson'),'USA')
        self.assertEqual(s.control_of('Fort Fisher'),'CSA')
        self.assertEqual(s.spaces['Fort Gadson'].naval_weapons,{})
        self.assertEqual(r.details['coastal_captures'],['Fort Gadson'])
        self.assertEqual(r.details['resources_destroyed'],[{'space':'Columbus, GA','value':3}])
        self.assertEqual(s.sw,{'USA':{'value':106,'direction':'+'},'CSA':{'value':93,'direction':'-'}})
        self.assertEqual(s.deck.discard,[15]);self.assertEqual(s.normal_round['USA'],1)

    def test_stale_prepared_plan_rejects_without_any_effect(self):
        s,d=position();plan=prepare_political_oc(s,'USA',12,['Falmouth','Lexington, KY','Frankfort'])
        s.sw['USA']['value']-=1
        err=self.atomic(s,lambda:play_prepared_political_oc(d,plan,None))
        self.assertEqual(err.subsystem,'stale_political_action')

    def test_partial_spending_is_explicitly_unsupported_not_declared_illegal(self):
        s,d=position();err=self.atomic(s,lambda:play_political_oc(d,'USA',12,['Falmouth']))
        self.assertIsInstance(err,RulesBlocked);self.assertEqual(err.subsystem,'partial_pc_spending')

    def test_counterfort_and_enemy_capital_pending_effects_cannot_be_evaded(self):
        s,d=nashville_position();s.spaces['Nashville'].fort='CSA';s.available_forts['CSA']-=1
        err=self.atomic(s,lambda:play_political_oc(d,'USA',15,['Nashville'],self.loc,resource_values=self.resources))
        self.assertEqual(err.subsystem,'fort_capture')
        s,d=position();transfer(s,'CSA','Richmond','Hanover');transfer(s,'USA','Cincinnati','Richmond');s.validate()
        err=self.atomic(s,lambda:play_political_oc(d,'USA',15,['Richmond'],self.loc,resource_values=self.resources))
        self.assertEqual(err.subsystem,'capital_capture')

    def test_displaced_own_capital_forbids_OC_payment(self):
        s,d=position();s.capitals['USA']=None
        err=self.atomic(s,lambda:play_political_oc(d,'USA',15,['Falmouth']))
        self.assertIsInstance(err,ValueError)

    def test_single_target_instant_CSA_zero_ends_without_another_round(self):
        s,d=nashville_position(scenario='campaign');s.sw['CSA']={'value':5,'direction':'-'}
        play_political_oc(d,'USA',15,['Nashville'],self.loc,resource_values=self.resources)
        self.assertTrue(s.game_over);self.assertEqual(s.result['winner'],'USA');self.assertEqual(s.phase,'game_over');self.assertIsNone(s.current_side)
        self.assertEqual(s.hands['CSA'],[9,10,18,32]);self.assertEqual(s.deck.discard,[15]);self.assertEqual(s.sw['CSA']['value'],0)
        self.assertIn('normal',s.result['reason'])

    def test_mid_card_instant_ending_is_blocked_instead_of_playing_past_it(self):
        s,d=nashville_position(scenario='campaign');s.sw['CSA']={'value':5,'direction':'-'}
        err=self.atomic(s,lambda:play_political_oc(d,'USA',12,['Nashville','Falmouth','Lexington, KY'],self.loc,resource_values=self.resources))
        self.assertEqual(err.subsystem,'mid_operation_victory')
        self.assertFalse(s.spaces['Nashville'].resource_destroyed);self.assertEqual(s.control_of('Falmouth'),None)

if __name__=='__main__':
    assert sha256((ROOT/'src/simulation/political_action.py').read_bytes()).hexdigest()==CODE,'Reviewed normalPC source changed; independent review is version-specific'
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(PoliticalReview);stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    paths=['src/simulation/political_action.py','tests/simulation/test_political_action.py','src/simulation/turns.py','src/simulation/phases.py','src/simulation/supply.py','src/simulation/state.py','src/simulation/graph.py','data/module_cards.json','data/rules_profile.json','data/simulation/map_east.json','data/simulation/map_center.json','data/simulation/map_west.json','evidence/simulation/political_action_review_assertions.py']
    receipt={'scope':'Independent selected normalOC political-action review; actualWorldState/actualmap/supply fixtures plus explicit unsupported boundaries; no fullgame/legalmenu claim','reviewed_source_sha256':CODE,'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'results':stream.getvalue(),'source_hashes':{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},'full_games':0,'physical_trials':0}
    (ROOT/'evidence/simulation/political_action_review_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(stream.getvalue());sys.exit(0 if result.wasSuccessful() else 1)
