"""Source-grounded LOC witnesses plus explicitly synthetic closure contracts.

The tiny graphs below test rule predicates, not printed-map completeness or
whole games. Actual244-space setup/map tests are identified separately.
"""
import unittest
from src.simulation.graph import MapGraph
from src.simulation.state import WorldState,SpaceState,StrategyDeck,new_1861_state
from src.simulation.supply import SupplyResolver,SupplyCompleteness


def closed_fixture(names=('O','M','S'),side='USA',resources=None,north='S',links=None,coastal=()):
    # Deliberately synthetic graph: no claim these names form a real game map.
    resources=resources or {}; spaces={n:SpaceState(n,'Test',side,pc=side,
        coastal_fort=n in coastal,resource_value=resources.get(n,0)) for n in names}
    spaces[names[0]].infantry[side]=1
    state=WorldState(seed=1,scenario='1861',spaces=spaces,deck=StrategyDeck.shuffled(1),
        sw={'USA':{'value':100,'direction':'-'},'CSA':{'value':100,'direction':'+'}},generals={})
    expected=[{'name':n,'state':'Test','initial_home_side':side} for n in names]
    nodes=[{'name':n,'state':'Test','reviewed':True,'properties':{'resource_value':resources.get(n,0),
        'port':n in coastal,'coastal_fort':n in coastal,'union_state_capital':False,'north_exit_rail':n==north}} for n in names]
    if links is None:links=list(zip(names,names[1:]))
    edges=[{'a':a,'b':b,'modes':['road'],'reviewed':True,'available_from_turn':1,
        'ordinary_strategy_movement':True,'blue_bar_at_endpoints':{a:False,b:False}} for a,b in links]
    graph=MapGraph(expected,[{'region':'test','nodes':nodes,'edges':edges}])
    return state,graph


def actual_partial_graph(graph,names,properties=None):
    # Real identifiers and any retained actual source edges; deliberately omit
    # outside records to ensure absent classifications/associations stay unknown.
    names=set(names);nodes=[]
    for n in sorted(names):
        raw=dict(graph.nodes[n]);raw['properties']=dict(raw['properties'])
        if properties and n in properties:raw['properties']=dict(properties[n])
        nodes.append(raw)
    edges=[e for e in graph.edges if e['a'] in names and e['b'] in names]
    return MapGraph([graph.expected[n] for n in sorted(names)],
                    [{'region':'partial-test','nodes':nodes,'edges':edges}])


class SupplyTests(unittest.TestCase):
    def test_actual_initial_union_garrisons_have_positive_paths(self):
        state=new_1861_state(101);graph=MapGraph.load();resolver=SupplyResolver(state,graph)
        names=[n for n,s in state.spaces.items() if s.infantry['USA']]
        self.assertEqual(len(names),12)
        for n in names:
            with self.subTest(n=n):
                r=resolver.loc('USA',n);self.assertEqual(r.status,'supplied',r.to_dict())
                self.assertEqual(r.path[0],n);self.assertEqual(r.path[-1],r.source)
                self.assertFalse(r.evidence['coastal_OOS_immunity_used_as_LOC'])

    def test_actual_richmond_and_arkansas_use_second_resources(self):
        state=new_1861_state(102);graph=MapGraph.load();resolver=SupplyResolver(state,graph)
        for n in ['Richmond','Winchester, VA','Manassas','Little Rock']:
            with self.subTest(n=n):
                r=resolver.loc('CSA',n);self.assertEqual(r.status,'supplied',r.to_dict())
                proof=r.evidence['source_evidence'];self.assertIn(proof['type'],{'paired_confederate_resource','open_blockade_port'})
                paired=proof.get('paired_source_path') or proof.get('required_resource_path')
                self.assertGreaterEqual(len(paired),2)

    def test_actual_arkansas_approach_needs_a_current_naval_fact(self):
        state=new_1861_state(102);graph=MapGraph.load()
        self.assertEqual(SupplyResolver(state,graph).loc('CSA','Fayetteville, AR').status,'unknown')
        # Official opening map/rulesp28 denies Union control over the Arkansas;
        # inject only the LittleRock crossing fact used by this actual witness.
        oracle=lambda n:False if n=='Little Rock' else None
        r=SupplyResolver(state,graph,oracle).loc('CSA','Fayetteville, AR')
        self.assertEqual(r.status,'supplied',r.to_dict())
        self.assertIn('Little Rock',r.path)

    def test_actual_coastal_landing_has_its_own_source_not_immunity(self):
        state=new_1861_state(103);graph=MapGraph.load();s=state.spaces['Fort Pulaski']
        s.infantry['USA']=1;s.pc=None
        self.assertEqual(s.control,'CSA')
        r=SupplyResolver(state,graph).loc('USA','Fort Pulaski')
        self.assertEqual((r.status,r.path,r.source),('supplied',('Fort Pulaski',),'Fort Pulaski'))
        self.assertIn('pp7-8',r.evidence['source_evidence']['basis'])
        self.assertFalse(r.evidence['coastal_OOS_immunity_used_as_LOC'])

    def test_missing_river_classification_cannot_make_Cincinnati_coastal(self):
        state=new_1861_state(42);full=MapGraph.load()
        props={'port':True,'coastal_fort':False,'resource_value':0,
               'union_state_capital':False,'north_edge_rail_exit':False}
        graph=actual_partial_graph(full,{'Cincinnati'},{'Cincinnati':props})
        r=SupplyResolver(state,graph,lambda _n:False).loc('USA','Cincinnati')
        self.assertEqual(r.status,'unknown')
        self.assertTrue(any('classification is unknown' in q for q in r.evidence['unresolved']))

    def test_missing_Morgan_graph_edge_does_not_make_Union_Mobile_unguarded(self):
        state=new_1861_state(42);full=MapGraph.load()
        state.spaces['Mobile'].infantry['CSA']=0;state.spaces['Memphis'].infantry['CSA']+=1
        state.spaces['Cincinnati'].infantry['USA']-=1;state.spaces['Mobile'].infantry['USA']=1
        state.spaces['Mobile'].pc='USA';state.validate()
        graph=actual_partial_graph(full,{'Mobile'})
        self.assertEqual(state.spaces['Fort Morgan'].control,'CSA')
        self.assertEqual(SupplyResolver(state,graph,lambda _n:False).loc('USA','Mobile').status,'unknown')

    def test_missing_Morgan_graph_edge_does_not_open_CSA_blockade_port(self):
        state=new_1861_state(42);full=MapGraph.load();state.spaces['Fort Morgan'].pc='USA';state.validate()
        # These are actual Mobile-Pollard-Greenville-Montgomery-Selma rails.
        graph=actual_partial_graph(full,{'Mobile','Pollard','Greenville, AL','Montgomery','Selma'})
        self.assertEqual(SupplyResolver(state,graph,lambda _n:False).loc('CSA','Mobile').status,'unknown')

    def test_New_Orleans_has_sea_source_with_Union_guard_despite_M_code(self):
        state=new_1861_state(42);full=MapGraph.load()
        state.spaces['Cincinnati'].infantry['USA']-=1;state.spaces['New Orleans'].infantry['USA']=1
        state.spaces['New Orleans'].pc='USA';state.spaces['Forts St. Philip/Jackson'].pc='USA';state.validate()
        graph=actual_partial_graph(full,{'New Orleans'})
        self.assertEqual(graph.nodes['New Orleans']['properties']['river_code'],'M')
        r=SupplyResolver(state,graph).loc('USA','New Orleans')
        self.assertEqual((r.status,r.path,r.source),('supplied',('New Orleans',),'New Orleans'))
        self.assertEqual(r.evidence['source_evidence']['type'],'coastal_sea_source')

    def test_actual_B_O_is_union_LOC_only(self):
        state=new_1861_state(104);graph=MapGraph.load();resolver=SupplyResolver(state,graph)
        edge=next(e for e in graph.edges if {e['a'],e['b']}=={'Grafton','Harpers Ferry'})
        self.assertTrue(resolver._land_allowed('USA','Grafton','Harpers Ferry',edge)[0])
        self.assertFalse(resolver._land_allowed('CSA','Grafton','Harpers Ferry',edge)[0])

    def test_actual_northeast_alabama_path_never_grants_LOC(self):
        state=new_1861_state(105);graph=MapGraph.load();resolver=SupplyResolver(state,graph)
        edge=next(e for e in graph.edges if {e['a'],e['b']}=={'Jacksonville, AL','Decatur, AL'})
        self.assertFalse(resolver._land_allowed('CSA',edge['a'],edge['b'],edge)[0])

    def test_actual_sumter_without_separate_route_proof_stays_unknown(self):
        state=new_1861_state(106);graph=MapGraph.load()
        self.assertEqual(SupplyResolver(state,graph).loc('CSA','Fort Sumter').status,'unknown')

    def test_force_own_enemy_PC_is_exempt_only_at_origin(self):
        state,graph=closed_fixture();state.spaces['O'].pc='CSA'
        resolver=SupplyResolver(state,graph)
        self.assertEqual(resolver.loc('USA','O').status,'supplied')
        state.spaces['M'].pc='CSA'
        self.assertEqual(resolver.loc('USA','O').status,'unknown')

    def test_enemy_infantry_cavalry_and_fort_block_land_transit(self):
        for kind in ['infantry','cavalry','fort']:
            with self.subTest(kind=kind):
                state,graph=closed_fixture();s=state.spaces['M']
                if kind=='infantry':s.infantry['CSA']=1
                elif kind=='fort':s.fort='CSA'
                else:s.cavalry=['Forrest'];state.cavalry['Forrest']={'side':'CSA','sp':1,'space':'M'}
                self.assertEqual(SupplyResolver(state,graph).loc('USA','O').status,'unknown')

    def test_same_resolver_rechecks_current_control_after_PC_change(self):
        state,graph=closed_fixture();resolver=SupplyResolver(state,graph)
        self.assertEqual(resolver.loc('USA','O').status,'supplied')
        state.spaces['M'].pc='CSA'
        self.assertEqual(resolver.loc('USA','O').status,'unknown')
        state.spaces['M'].pc='USA'
        self.assertEqual(resolver.loc('USA','O').status,'supplied')

    def test_single_resource_does_not_supply_itself(self):
        state,graph=closed_fixture(('R',),side='CSA',resources={'R':1},north=None)
        self.assertEqual(SupplyResolver(state,graph).loc('CSA','R').status,'unknown')

    def test_resource_pair_witness_is_not_a_self_loop(self):
        state,graph=closed_fixture(('O','R1','R2'),side='CSA',resources={'R1':1,'R2':3},north=None)
        r=SupplyResolver(state,graph).loc('CSA','O')
        self.assertEqual(r.status,'supplied')
        pair=r.evidence['source_evidence']['paired_source_path']
        self.assertNotEqual(pair[0],pair[-1]);self.assertEqual(set(pair),{'R1','R2'})

    def test_two_ports_without_resource_cannot_certify_each_other(self):
        state,graph=closed_fixture(('Sabine City','New Orleans'),side='CSA',north=None)
        self.assertEqual(SupplyResolver(state,graph).loc('CSA','Sabine City').status,'unknown')

    def test_St_Marks_activation_cannot_be_guessed(self):
        state,graph=closed_fixture(('St. Marks','R'),side='CSA',resources={'R':3},north=None)
        for value in [None,False]:
            self.assertEqual(SupplyResolver(state,graph,event117_active=value).loc('CSA','St. Marks').status,'unknown')
        self.assertEqual(SupplyResolver(state,graph,event117_active=True).loc('CSA','St. Marks').status,'supplied')

    def test_coastal_OOS_immunity_does_not_give_CSA_a_LOC(self):
        state,graph=closed_fixture(('Fort Sumter',),side='CSA',north=None,coastal=('Fort Sumter',))
        r=SupplyResolver(state,graph).loc('CSA','Fort Sumter')
        self.assertEqual(r.status,'unknown');self.assertFalse(r.evidence['coastal_OOS_immunity_used_as_LOC'])

    def test_confederate_blue_bar_needs_actual_naval_fact(self):
        state,graph=closed_fixture(('O','R1','R2'),side='CSA',resources={'R1':1,'R2':3},north=None)
        e=graph.edges[0];e['blue_bar_at_endpoints']['R1']=True
        # The graph owns copied adjacency references to its edge records.
        self.assertEqual(SupplyResolver(state,graph).loc('CSA','O').status,'unknown')
        self.assertEqual(SupplyResolver(state,graph,lambda _n:True).loc('CSA','O').status,'unknown')
        self.assertEqual(SupplyResolver(state,graph,lambda _n:False).loc('CSA','O').status,'supplied')

    def test_unknown_endpoint_bar_is_not_false(self):
        state,graph=closed_fixture();graph.edges[0]['blue_bar_at_endpoints']['M']=None
        self.assertEqual(SupplyResolver(state,graph).loc('USA','O').status,'unknown')

    def test_river_permission_and_enemy_control_exception_are_separate(self):
        state,graph=closed_fixture();graph.edges[0]['modes']=['river'];state.spaces['M'].pc='CSA';state.spaces['M'].infantry['CSA']=1
        class Oracle:
            def __init__(self,control):self.control=control
            def naval_control(self,_n):return self.control
            def river_loc_allowed(self,*_args):return True
        self.assertEqual(SupplyResolver(state,graph).loc('USA','O').status,'unknown')
        self.assertEqual(SupplyResolver(state,graph,Oracle(False)).loc('USA','O').status,'unknown')
        self.assertEqual(SupplyResolver(state,graph,Oracle(True)).loc('USA','O').status,'supplied')
        state.spaces['M'].fort='CSA'
        self.assertEqual(SupplyResolver(state,graph,Oracle(True)).loc('USA','O').status,'unknown')

    def test_river_ironclad_blocks_but_torpedoes_do_not(self):
        state,graph=closed_fixture();graph.edges[0]['modes']=['river']
        class Oracle:
            def naval_control(self,_n):return True
            def river_loc_allowed(self,*_args):return True
        state.spaces['M'].naval_weapons={'ironclad':'CSA'}
        self.assertEqual(SupplyResolver(state,graph,Oracle()).loc('USA','O').status,'unknown')
        state.spaces['M'].naval_weapons={'torpedoes':'CSA'}
        self.assertEqual(SupplyResolver(state,graph,Oracle()).loc('USA','O').status,'supplied')

    def test_no_OOS_without_all_four_completeness_certificates(self):
        state,graph=closed_fixture(('O',),north=None)
        keys=['land_complete','river_complete','naval_complete','sources_complete']
        for missing in keys:
            kwargs={k:k!=missing for k in keys}
            r=SupplyResolver(state,graph,completeness=SupplyCompleteness(**kwargs)).loc('USA','O')
            self.assertEqual(r.status,'unknown')
        r=SupplyResolver(state,graph,completeness=SupplyCompleteness(True,True,True,True)).loc('USA','O')
        self.assertEqual(r.status,'out_of_supply')

    def test_enemy_PC_north_exit_supplies_only_a_unit_standing_in_it(self):
        # Settled ruling on 8.1/8.2: the exit is the last space of the LOC.
        complete=SupplyCompleteness(True,True,True,True)
        state,graph=closed_fixture(('O',),north='O');state.spaces['O'].pc='CSA'
        self.assertEqual(SupplyResolver(state,graph,completeness=complete).loc('USA','O').status,'supplied')
        state,graph=closed_fixture(('O','S'),north='S');state.spaces['S'].pc='CSA'
        self.assertEqual(SupplyResolver(state,graph,completeness=complete).loc('USA','O').status,'out_of_supply')

    def test_confederate_ironclad_denies_a_port_as_union_sea_source(self):
        # 6.62: the ironclad denies naval control of its space; 8.12: torpedoes do not.
        complete=SupplyCompleteness(True,True,True,True)
        state,graph=closed_fixture(('O','S'),north=None,coastal=('S',))
        state.spaces['S'].naval_weapons={'ironclad':'CSA'}
        self.assertEqual(SupplyResolver(state,graph,completeness=complete).loc('USA','O').status,'out_of_supply')
        state.spaces['S'].naval_weapons={'torpedoes':'CSA'}
        self.assertEqual(SupplyResolver(state,graph,completeness=complete).loc('USA','O').status,'supplied')

    def test_central_north_exit_alias_is_supported(self):
        state,graph=closed_fixture();p=graph.nodes['S']['properties'];p.pop('north_exit_rail');p['north_edge_rail_exit']=True
        self.assertEqual(SupplyResolver(state,graph).loc('USA','O').status,'supplied')


if __name__=='__main__':unittest.main()
