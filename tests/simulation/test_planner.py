"""Public-constructor contracts; no complete bot game or parity claim."""
from copy import deepcopy
import unittest

from src.policy import load_dispatches,load_cards
from src.simulation.controller import initialize_dispatches,prepare_normal_dispatch
from src.simulation.graph import MapGraph
from src.simulation.planner import Assessment,generate_proposals,plan_normal
from src.simulation.state import new_1861_state
from src.simulation.turns import TurnDriver

GRAPH=MapGraph.load()
DISPATCH=next(c for c in load_dispatches() if c['id']=='USA-01')


def start():
    s=new_1861_state(1);initialize_dispatches(s);d=TurnDriver(s);d.deal();d.choose_first();prepare_normal_dispatch(s)
    return s,s.public_view('USA')


class Rules:
    dispatch=DISPATCH
    def __init__(self,unknown=None,execution=True,scan=True):
        self.unknown=unknown;self.execution=execution;self.scan=scan;self.seen=[]
    def global_context(self,view,dispatch):return {'public_priority_scan_complete':self.scan}
    def assess(self,view,dispatch,p):
        self.seen.append(p)
        if p.kind=='politics' and p.card_number==64 and p.target=='Jefferson City':
            return Assessment(True,candidate_fields={'meaningful':True,'tier':6},execution_supported=self.execution)
        if self.unknown==p.kind:return Assessment(None,'Unimplemented source-specific rule')
        return Assessment(False,'Fixture rules service excludes this action')


class PlannerTests(unittest.TestCase):
    def test_actual_seed_one_public_generation_has_actual_payments_and_no_enemy_events(self):
        s,v=start();p=generate_proposals(v,GRAPH,DISPATCH,Rules())
        self.assertEqual(v['own_hand'],[35,66,64,58])
        self.assertGreater(len(p),100)
        self.assertTrue(all(x.card_number in v['own_hand'] for x in p))
        self.assertEqual(len({x.id for x in p}),len(p))
        self.assertFalse(any(x.kind=='move' and x.payload['kind']=='ARMY' for x in p)) # McDowell3OC unavailable.
        self.assertTrue(any(x.kind=='politics' and x.card_number==64 for x in p))
        self.assertTrue(any(x.use=='EC' and x.card_number==35 and x.payload['choices']=={'army':'Army of the Potomac'} for x in p))
        # Wilson's Creek (#66) is proposed as the leaderless Corps move it buys.
        self.assertTrue(any(x.kind=='move' and x.use=='EC' and x.payload.get('leaderless') for x in p if x.card_number==66))
        self.assertFalse(any(x.payload.get('choices',{}).get('selector_unresolved') for x in p if x.card_number==66))
        cards=load_cards()
        self.assertTrue(all(cards[x.card_number]['ops']>=
            (x.payload['infantry'] if x.payload['kind']=='DIVISION' else v['generals'][x.payload['commander']]['strategy'])
            for x in p if x.kind=='move' and x.use=='OC'))

    def test_deterministic_generation_ignores_opposing_identity_permutation(self):
        s,v=start();s.hands['CSA'].reverse();other=s.public_view('USA')
        self.assertEqual(v,other)
        self.assertEqual(generate_proposals(v,GRAPH,DISPATCH,Rules()),generate_proposals(other,GRAPH,DISPATCH,Rules()))

    def test_no_hidden_or_future_state_accepted_as_policy_input(self):
        _,v=start()
        for key in ['hands','opponent_hand','deck','seed','dice_rng_state','draw_pile']:
            bad=deepcopy(v);bad[key]={}
            with self.assertRaises(ValueError):plan_normal(bad,GRAPH,Rules())

    def test_unresolved_command_and_naval_functions_are_explicit(self):
        _,v=start();p=generate_proposals(v,GRAPH,DISPATCH,Rules())
        self.assertTrue(any(x.kind=='relief' and x.payload['selection_unresolved'] for x in p))
        self.assertTrue(any(x.kind=='reorganize' and x.payload['selection_unresolved'] for x in p))
        # One actual3OC is needed for ordinary naval proposals; seed1 hand max2.
        self.assertFalse(any(x.kind=='naval' for x in p))

    def test_public_priority_scan_is_required_before_ordinary_choice(self):
        _,v=start();d=plan_normal(v,GRAPH,Rules(scan=False))
        self.assertTrue(d.blocked);self.assertIsNone(d.proposal)
        self.assertIn('priority scan',d.reason)

    def test_certified_choice_retains_chosen_unsupported_executor(self):
        _,v=start();rules=Rules(execution=False)
        d=plan_normal(v,GRAPH,rules)
        self.assertFalse(d.blocked)
        self.assertEqual(d.proposal.kind,'politics');self.assertEqual(d.proposal.card_number,64)
        self.assertEqual(d.proposal.target,'Jefferson City')
        self.assertFalse(d.diagnostics['selected_execution_supported'])
        self.assertFalse(d.diagnostics['full_policy_constructor_ready'])
        self.assertTrue(d.diagnostics['construction_limits'])

    def test_unknown_earlier_purpose_blocks_later_certified_action(self):
        _,v=start()
        dispatch={**DISPATCH,'purposes':['COMMAND','POLITICS','EVENT']}
        d=plan_normal(v,GRAPH,Rules(unknown='relief'),dispatch)
        self.assertTrue(d.blocked)
        self.assertTrue(any(r['kind']=='relief' for r in d.diagnostics['unresolved_precedence']))

    def test_unknown_later_purpose_does_not_override_known_purpose(self):
        _,v=start()
        dispatch={**DISPATCH,'purposes':['POLITICS','COMMAND','EVENT']}
        d=plan_normal(v,GRAPH,Rules(unknown='relief'),dispatch)
        self.assertFalse(d.blocked)
        self.assertGreater(d.diagnostics['unresolved_count'],0)

    def test_rule_service_cannot_rewrite_card_ownership_or_action_identity(self):
        _,v=start()
        class Bad(Rules):
            def assess(self,view,dispatch,p):return Assessment(True,candidate_fields={'card_number':999})
        with self.assertRaises(ValueError):plan_normal(v,GRAPH,Bad())

    def test_rule_service_mutation_of_proposal_or_public_input_is_rejected(self):
        _,v=start()
        class BadPayload(Rules):
            def assess(self,view,dispatch,p):
                p.payload['free_sp']=100
                return Assessment(False)
        with self.assertRaises(ValueError):plan_normal(v,GRAPH,BadPayload())
        class BadView(Rules):
            def assess(self,view,dispatch,p):
                view['blockade']=99
                return Assessment(False)
        with self.assertRaises(ValueError):plan_normal(v,GRAPH,BadView())

    def test_only_one_actual_strategy_card_is_proposed_no_implicit_activation(self):
        s,v=start();before=s.canonical_hash();view_before=deepcopy(v)
        d=plan_normal(v,GRAPH,Rules())
        self.assertEqual(s.canonical_hash(),before);self.assertEqual(v,view_before)
        self.assertFalse(d.blocked)
        self.assertEqual(d.proposal.payload,{'targets':('Jefferson City',)})
        self.assertEqual(s.normal_round['USA'],0)

    def test_army_field_package_preserves_soft_capital_guard(self):
        s,v=start();s.hands['USA'].remove(58);s.deck.draw_pile.append(58)
        s.deck.draw_pile.remove(12);s.hands['USA'].append(12)
        v=s.public_view('USA');p=generate_proposals(v,GRAPH,DISPATCH,Rules())
        armies=[x for x in p if x.kind=='move' and x.payload['kind']=='ARMY' and x.package=='field']
        self.assertTrue(armies)
        self.assertTrue(all(x.payload['infantry']==4 for x in armies))
        self.assertTrue(all(x.payload['commander']=='McDowell' for x in armies))

    def test_unqualified_own_special_has_no_false_event_proposal(self):
        s,v=start()
        # Construct an actual single-card hand preserving each deck identity.
        s.deck.draw_pile.extend(s.hands['USA']);s.hands['USA']=[]
        s.deck.draw_pile.remove(82);s.hands['USA']=[82]
        v=s.public_view('USA')
        p=generate_proposals(v,GRAPH,DISPATCH,Rules())
        self.assertFalse(any(x.use=='EC' and x.card_number==82 for x in p))
        self.assertFalse(any(x.use=='DISCARD' for x in p))
        self.assertTrue(any(x.use=='OC' for x in p))


    def test_the_failure_only_rescue_compares_only_formations_that_fight(self):
        from types import SimpleNamespace
        from src.policy import Candidate,PublicContext
        from src.simulation.planner import _bounded_known_candidates
        view={'generals':{g:{'offense':2} for g in ('A','B','C','D')}}
        context=PublicContext('USA',(5,),cards_left=1)
        rows=[('a','A',6,True,1),('b','B',5,True,1),('c','C',4,True,2),('d','D',0,False,None)]
        cands,by_id,assessed=[],{},{}
        for cid,general,inf,battle,total in rows:
            cands.append(Candidate(cid,'ATTACK',5,'OC','Richmond',legal=True,requires_battle=battle,
                                   favorable_pairs=0 if battle else None,prospect_outcome='capture_and_survive' if battle else None,
                                   meaningful=True,tier=3))
            by_id[cid]=SimpleNamespace(kind='move',payload={'kind':'CORPS','origin':'X'+cid,'commander':general,'infantry':inf})
            assessed[cid]=SimpleNamespace(details={} if total is None else {'offensive_total':total})
        chosen,report=_bounded_known_candidates(view,DISPATCH,context,cands,by_id,assessed)
        self.assertNotIn('rescue_unresolved',report['ATTACK'])      # the raid has no battle to compare
        self.assertIn('c',[c.id for c in chosen])                   # the third fighting formation is the rescue


if __name__=='__main__':unittest.main()
