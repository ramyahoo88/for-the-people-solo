import json
from pathlib import Path
import unittest

from src.simulation.state import new_1861_state,WorldState,RulesBlocked
from src.simulation.graph import MapGraph
from src.simulation.runner import attach_known_map_properties,input_hashes
from src.simulation.controller import initialize_dispatches,policy_view
from src.simulation.services import RulesServices,PublicPriorityScan,public_hash
from src.simulation.planner import ActionProposal
from src.simulation.board_events import play_board_event
from src.simulation.turns import TurnDriver

ROOT=Path(__file__).resolve().parents[2]


class RuleServiceTests(unittest.TestCase):
    def setUp(self):
        self.s=new_1861_state(1);self.g=MapGraph.load();attach_known_map_properties(self.s,self.g)
        initialize_dispatches(self.s)

    def card(self,side,n):
        self.s.deck.draw_pile.remove(n);self.s.hands[side].append(n)
        self.s.phase='strategy';self.s.current_side=side

    def test_bound_public_rule_query_preserves_real_state(self):
        service=RulesServices(self.s,self.g);view=policy_view(self.s,'USA');before=self.s.canonical_hash()
        result=service.loc_status(view,'USA','Washington, DC')
        self.assertEqual(result.status,'supplied');self.assertEqual(before,self.s.canonical_hash())

    def test_stale_or_private_views_rejected(self):
        service=RulesServices(self.s,self.g);view=policy_view(self.s,'USA')
        view['own_hand']=[81]
        with self.assertRaises(ValueError):service.loc_status(view,'USA','Washington, DC')
        view=policy_view(self.s,'USA');view['deck']={}
        with self.assertRaises(ValueError):service.loc_status(view,'USA','Washington, DC')

    def test_no_invented_global_priority_scan(self):
        service=RulesServices(self.s,self.g);view=policy_view(self.s,'USA');dispatch=view['face_up_dispatch']
        self.assertFalse(service.global_context(view,dispatch)['public_priority_scan_complete'])
        service.priority_scan=PublicPriorityScan(public_hash(view),'constructed source-reviewed position',True)
        self.assertTrue(service.global_context(view,dispatch)['public_priority_scan_complete'])
        self.s.spaces['Cairo'].infantry['USA']+=1;view=policy_view(self.s,'USA')
        self.assertFalse(service.global_context(view,dispatch)['public_priority_scan_complete'])

    def test_political_assessment_never_spends_card_or_draws_die(self):
        self.card('USA',15);service=RulesServices(self.s,self.g);view=policy_view(self.s,'USA')
        proposal=ActionProposal('politics','USA',15,'OC','POLITICS','Kansas City',{'targets':('Kansas City',)})
        before=self.s.to_dict();a=service.assess(view,view['face_up_dispatch'],proposal)
        self.assertTrue(a.legal);self.assertEqual(before,self.s.to_dict())
        service.execute(proposal);self.assertEqual(self.s.control_of('Kansas City'),'USA')
        self.assertEqual(self.s.normal_round['USA'],1)

    def test_actual_case20_selects_distinct_spaces_and_never_last_sp(self):
        self.card('CSA',20);service=RulesServices(self.s,self.g)
        r=play_board_event(TurnDriver(self.s),'CSA',20,context=service.event_context())
        losses=r.details['infantry_removed']
        self.assertEqual(len(losses),2);self.assertEqual(len({x['space'] for x in losses}),2)
        self.assertTrue(all(self.s.spaces[x['space']].infantry['USA']>=1 for x in losses))
        self.assertEqual(self.s.total_infantry('USA'),17)

    def test_actual_case31_distinct_and_real_actor_choice(self):
        self.card('USA',31);service=RulesServices(self.s,self.g)
        r=play_board_event(TurnDriver(self.s),'USA',31,context=service.event_context())
        self.assertEqual(self.s.total_infantry('CSA'),11)
        self.assertEqual(len({x['space'] for x in r.details['infantry_removed']}),2)

    def test_actual_case39_honors_printed_geographic_exhaustion(self):
        self.card('CSA',39);service=RulesServices(self.s,self.g)
        r=play_board_event(TurnDriver(self.s),'CSA',39,context=service.event_context())
        self.assertEqual(self.s.total_infantry('USA'),16)
        self.assertTrue(all(self.s.spaces[x['space']].state in {'Pennsylvania','Maryland','New Jersey','DC'}
                            for x in r.details['infantry_removed']))

    def test_saved_kernel_progresses_all_seven_actual_summer_reinforcement_steps(self):
        state=WorldState.from_dict(json.loads((ROOT/'evidence/simulation/turn_integration_state_initial.json').read_text()))
        self.assertEqual((state.turn,state.phase),(2,'reinforcement_A_USA'))
        service=RulesServices(state,self.g);driver=TurnDriver(state);service.register_phases(driver)
        phases=[]
        while state.phase!='deal':
            phases.append(state.phase);driver.advance_phase()
        self.assertEqual(phases,['reinforcement_A_USA','reinforcement_A_CSA','reinforcement_B_USA',
            'reinforcement_B_CSA','reinforcement_C_USA','reinforcement_C_CSA','general_reveal'])
        self.assertEqual((state.total_infantry('USA'),state.total_infantry('CSA'),len(state.cavalry)),(36,24,1))
        self.assertEqual(state.sw,{'USA':{'value':103,'direction':'+'},'CSA':{'value':100,'direction':'+'}})
        self.assertFalse(any(g['status']=='face_down' for g in state.generals.values()))
        #Default B is explicitly zero legal discretionary transfers; this
        #script checks phase integration, not the full paper reinforcement AI.
        self.assertEqual(state.normal_round,{'USA':4,'CSA':4})
        self.assertFalse(state.game_over)

    def test_input_bindings_include_new_actual_naval_network(self):
        hashes=input_hashes()
        self.assertIn('data/simulation/naval_network.json',hashes)
        self.assertIn('src/simulation/reorganization.py',hashes)
        self.assertIn('src/simulation/services.py',hashes)
        self.assertIn('scripts/run_operator_pilot.py',hashes)
        self.assertIn('docs/FORCE_PROCEDURE.md',hashes)
        self.assertIn('docs/DESIGN_SPECIFICATION.md',hashes)

    def military_proposal(self):
        self.card('USA',12)
        edge=next(e for e in self.g.edges if {e['a'],e['b']}=={'St. Louis','Ironton'} and 'rail' in e['modes'])
        return ActionProposal('move','USA',12,'OC','MANEUVER','Ironton',{
            'kind':'CORPS','commander':'Fremont','origin':'St. Louis','infantry':2,
            'companions':(),'cavalry':(),'army':None,'second_in_command':None,
            'steps':({'action':'move','destination':'Ironton','edge_id':edge['source_record_id'],'mode':'rail'},),
            'route':('St. Louis','Ironton'),'edge_ids':(edge['source_record_id'],),
            'objective_target':'Ironton','expected_enemy_entry':False})

    def test_generated_corps_payload_executes_actual_steps_without_metadata_type_error(self):
        proposal=self.military_proposal()
        #This single sourced StLouis-Ironton neighborhood is deliberately
        #certified; this is not a whole-board policy-coverage declaration.
        service=RulesServices(self.s,self.g,local_connectivity_complete=True)
        service.enable_responses()
        service.execute(proposal)
        self.assertEqual(self.s.generals['Fremont']['space'],'Ironton')
        self.assertEqual(self.s.spaces['Ironton'].infantry['USA'],2)
        self.assertEqual(self.s.spaces['St. Louis'].infantry['USA'],0)
        self.assertEqual(self.s.normal_round['USA'],1)
        self.assertEqual(self.s.deck.discard,[12])

    def test_corrupt_or_unknown_generated_move_annotations_reject_before_payment(self):
        proposal=self.military_proposal();service=RulesServices(self.s,self.g)
        before=self.s.canonical_hash()
        for field,value in [('origin','Cairo'),('route',('St. Louis','Cairo')),('edge_ids',('not-an-edge',)),('free_move',True)]:
            with self.subTest(field=field):
                old=dict(proposal.payload);proposal.payload[field]=value
                with self.assertRaises(ValueError):service.execute(proposal)
                self.assertEqual(before,self.s.canonical_hash())
                proposal.payload.clear();proposal.payload.update(old)

    def test_actual_division_bridge_rejects_extra_pieces_then_executes_paid_four_step_route(self):
        self.card('USA',15);service=RulesServices(self.s,self.g,local_connectivity_complete=True)
        service.enable_responses();before=self.s.canonical_hash()
        route=('Cincinnati','Washington, OH','Jackson, OH','Parkersburg','Charleston, WV')
        steps=[]
        for a,b in zip(route,route[1:]):
            e=next(e for e in self.g.edges if {e['a'],e['b']}=={a,b} and ('road' in e['modes'] or 'rail' in e['modes']))
            steps.append({'action':'move','destination':b,'edge_id':e['source_record_id'],
                          'mode':'rail' if 'rail' in e['modes'] else 'road'})
        proposal=ActionProposal('move','USA',15,'OC','MANEUVER',route[-1],{
            'kind':'DIVISION','origin':route[0],'infantry':1,'steps':steps,'commander':'Butler',
            'route':route,'edge_ids':tuple(s['edge_id'] for s in steps)})
        with self.assertRaises(ValueError):service.execute(proposal)
        self.assertEqual(before,self.s.canonical_hash())
        proposal.payload['commander']=None;service.execute(proposal)
        self.assertEqual(self.s.spaces['Cincinnati'].infantry['USA'],0)
        self.assertEqual(self.s.spaces['Charleston, WV'].infantry['USA'],1)
        self.assertIsNone(self.s.spaces['Charleston, WV'].pc)
        self.assertEqual(self.s.total_infantry('USA'),19)
        self.assertEqual(self.s.deck.discard,[15]);self.assertEqual(self.s.normal_round['USA'],1)

    def test_action_kind_use_mismatch_rejects_before_payment_or_state_change(self):
        self.card('USA',15);service=RulesServices(self.s,self.g);before=self.s.canonical_hash()
        for kind,use,payload in [('politics','EC',{'targets':['Kansas City']}),('event','OC',{}),
                                 ('discard','OC',{}),('naval','DISCARD',{})]:
            with self.subTest(kind=kind,use=use):
                proposal=ActionProposal(kind,'USA',15,use,'POLITICS','Kansas City',payload)
                with self.assertRaises(ValueError):service.execute(proposal)
                self.assertEqual(before,self.s.canonical_hash())

    def test_mismatched_use_assessment_is_illegal_without_speculative_execution(self):
        self.card('USA',15);service=RulesServices(self.s,self.g);before=self.s.canonical_hash()
        view=policy_view(self.s,'USA')
        proposal=ActionProposal('politics','USA',15,'EC','POLITICS','Kansas City',{'targets':['Kansas City']})
        assessment=service.assess(view,view['face_up_dispatch'],proposal)
        self.assertFalse(assessment.legal);self.assertEqual(before,self.s.canonical_hash())

    def test_selected_campaign_without_actual_adaptive_selector_stops_before_payment(self):
        self.card('USA',85);service=RulesServices(self.s,self.g);before=self.s.canonical_hash()
        for kind in ('campaign','event'):
            with self.subTest(kind=kind):
                proposal=ActionProposal(kind,'USA',85,'EC','CAMPAIGN','Manassas',{})
                with self.assertRaises(RulesBlocked) as got:service.execute(proposal)
                self.assertEqual(got.exception.subsystem,'campaign_policy')
                self.assertEqual(before,self.s.canonical_hash())


if __name__=='__main__':unittest.main()
