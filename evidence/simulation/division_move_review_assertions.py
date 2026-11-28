"""Independent bounded Division-move review; constructed actual-world positions.

No complete prior history, candidate coverage or game result is claimed. A
passage certificate is based on the actual reviewed land graph: if ANY current
enemy general/Army is adjacent to an entered space it conservatively blocks.
"""
from pathlib import Path
from hashlib import sha256
import io,json,sys,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from src.simulation.state import new_1861_state,RulesBlocked
from src.simulation.graph import MapGraph
from src.simulation.turns import TurnDriver,hand_size
from src.simulation.division_move import prepare_division_move,play_prepared_division,UnopposedPassage
CODE='5a568cc94793ffdb78a485a4dd7e78748593abe456e6e3254221794a78ba444d'


def fixture(side='USA',card=15,turn=1):
    s=new_1861_state(817,scenario='1861' if turn<=3 else 'campaign');g=MapGraph.load();s.turn=turn
    # Actual normal hand1/opponent0 late in a4/7-card turn, all130 zones remain
    # conserved. Previous plays are declared fixtures, not a generated history.
    spent=[n for n in range(1,131) if n not in {card,14,81,82}][:2*hand_size(turn)-1]
    drawn=set(spent+[card]);s.deck.draw_pile=[n for n in s.deck.draw_pile if n not in drawn]
    s.deck.hands={'USA':[],'CSA':[]};s.hands[side]=[card];s.deck.discard=spent;s.deck.draws=len(drawn)
    s.phase='strategy';s.current_side=side;s.normal_round={'USA':hand_size(turn)-1,'CSA':hand_size(turn)-1};s.strategy_round=2*(hand_size(turn)-1)
    for n,p in s.spaces.items():p.resource_value=g.nodes[n]['properties']['resource_value']
    s.validate();return s,TurnDriver(s),g


def transfer(s,side,a,b,amount=1):s.spaces[a].infantry[side]-=amount;s.spaces[b].infantry[side]+=amount


def eid(g,a,b,mode=None,*,bar_at=None,partition=None):
    choices=[e for e in g.edges if {e['a'],e['b']}=={a,b} and (mode is None or mode in e['modes'])]
    if bar_at is not None:choices=[e for e in choices if e['blue_bar_at_endpoints']==bar_at]
    if partition is not None:choices=[e for e in choices if e['partition']==partition]
    assert choices,(a,b,mode,bar_at,partition)
    return choices[0]['source_record_id']


def ids(g,path,mode=None):return tuple(eid(g,a,b,mode) for a,b in zip(path,path[1:]))


def passage(graph):
    def provider(work,plan):
        enemy='CSA' if plan.side=='USA' else 'USA'
        assert not work.hands[enemy]
        checked=[];adjacent=[]
        for n,s in work.spaces.items():
            enemy_sp=s.infantry[enemy]+sum(work.cavalry[c]['sp'] for c in s.cavalry if work.cavalry[c]['side']==enemy)
            if enemy_sp and (s.army is not None or any(work.generals[q]['side']==enemy for q in s.generals)):
                checked.append(n)
                neighbors={other for other,_ in graph.structural_neighbors(n,mode='land',turn=work.turn)}
                if neighbors & set(plan.route[1:]):adjacent.append(n)
        return UnopposedPassage(work.canonical_hash(),plan.route,plan.edge_ids,tuple(sorted(checked)),tuple(sorted(adjacent)),
            ('5.81','4.25','5.10','10.24'),
            'Actual enemy hand count0; all actual enemy general/Army formations checked against each entered node on independently reviewed ordinary land graph. Any adjacent organization conservatively requires its real interception handler; no hidden card identity or success roll inferred.')
    return provider


class DivisionReview(unittest.TestCase):
    def atomic(self,s,call,expected=(RulesBlocked,ValueError)):
        before=s.canonical_hash()
        with self.assertRaises(expected) as caught:call()
        self.assertEqual(before,s.canonical_hash());return caught.exception

    def test_real_three_OC_moves_two_infantry_without_pickup_PC_or_general(self):
        s,d,g=fixture(card=12);transfer(s,'USA','Columbus, OH','Cincinnati');transfer(s,'USA','Springfield, IL','Falmouth');s.validate()
        path=('Cincinnati','Falmouth','Lexington, KY');p=prepare_division_move(s,g,'USA',12,2,path,ids(g,path))
        pcs={n:x.pc for n,x in s.spaces.items()};generals={n:list(x.generals) for n,x in s.spaces.items()};old_sw=json.loads(json.dumps(s.sw));old_draws=s.deck.draws;old_discard=s.deck.discard[:]
        receipt=play_prepared_division(d,g,p,passage(g))
        self.assertEqual([s.spaces[n].infantry['USA'] for n in path],[0,1,2]);self.assertEqual(s.total_infantry('USA'),19);self.assertEqual(s.total_infantry('CSA'),13)
        self.assertEqual({n:x.pc for n,x in s.spaces.items()},pcs);self.assertEqual({n:x.generals for n,x in s.spaces.items()},generals);self.assertEqual(s.sw,old_sw)
        self.assertEqual(s.deck.discard,old_discard+[12]);self.assertEqual(s.deck.draws,old_draws)
        self.assertEqual(receipt.details['sp_picked_up'],0);self.assertEqual(s.normal_round['USA'],4)
        s,d,g=fixture(card=15);transfer(s,'USA','Columbus, OH','Cincinnati')
        self.atomic(s,lambda:prepare_division_move(s,g,'USA',15,2,path,ids(g,path)),ValueError)

    def test_entire_friendly_rail_seven_not_eight_and_origin_must_be_friendly(self):
        s,d,g=fixture();allowed={'Illinois','Indiana','Ohio','Missouri'}
        def search(path):
            if len(path)==9:return tuple(path)
            for n,e in g.structural_neighbors(path[-1],mode='rail',turn=1):
                if n not in path and s.spaces[n].state in allowed and s.spaces[n].control=='USA':
                    answer=search(path+[n])
                    if answer:return answer
        path=search(['St. Louis']);self.assertIsNotNone(path)
        p=prepare_division_move(s,g,'USA',15,1,path[:8],ids(g,path[:8],'rail'));self.assertTrue(p.rail_bonus);self.assertEqual(p.movement_allowance,7)
        self.atomic(s,lambda:prepare_division_move(s,g,'USA',15,1,path,ids(g,path,'rail')),ValueError)
        old=s.spaces['St. Louis'].pc;s.spaces['St. Louis'].pc=None
        self.atomic(s,lambda:prepare_division_move(s,g,'USA',15,1,path[:8],ids(g,path[:8],'rail')),ValueError)
        s.spaces['St. Louis'].pc=old
        play_prepared_division(d,g,p,passage(g));self.assertEqual(s.spaces['St. Louis'].infantry['USA'],1);self.assertEqual(s.spaces[path[7]].infantry['USA'],1)

    def test_5_42_neutral_vs_friendly_border_and_original_Union_exception(self):
        s,d,g=fixture();s.spaces['Falmouth'].pc='CSA';path=('Cincinnati','Falmouth')
        self.atomic(s,lambda:prepare_division_move(s,g,'USA',15,1,path,ids(g,path)),ValueError)
        for n,x in s.spaces.items():
            if x.state=='Kentucky' and n not in {'Falmouth','Columbus, KY'}:x.pc='USA'
        s.state_control['Kentucky']='USA';s.border_first_control['Kentucky']='USA';p=prepare_division_move(s,g,'USA',15,1,path,ids(g,path));play_prepared_division(d,g,p,passage(g))
        self.assertEqual(s.spaces['Falmouth'].infantry['USA'],1);self.assertEqual(s.control_of('Falmouth'),'CSA')
        s,d,g=fixture();s.spaces['Baltimore'].pc='CSA';path=('Frederick','Baltimore');p=prepare_division_move(s,g,'USA',15,1,path,ids(g,path));play_prepared_division(d,g,p,passage(g))
        self.assertEqual(s.control_of('Baltimore'),'CSA');self.assertEqual(s.spaces['Baltimore'].infantry['USA'],1)
        s,d,g=fixture('CSA');transfer(s,'USA','Harpers Ferry','Pittsburgh',2);transfer(s,'USA','Frederick','Pittsburgh');transfer(s,'CSA','Richmond','Harpers Ferry');s.spaces['Harpers Ferry'].pc='CSA';s.validate()
        path=('Harpers Ferry','Frederick');self.atomic(s,lambda:prepare_division_move(s,g,'CSA',15,1,path,ids(g,path)),ValueError)

    def test_6_26_parallel_Cairo_Paducah_roads_check_the_actual_bar(self):
        s,d,g=fixture('CSA');transfer(s,'USA','Cairo','Springfield, IL');transfer(s,'CSA','Richmond','Cairo');s.spaces['Cairo'].pc='CSA';s.spaces['Cairo'].fort='CSA';s.available_forts['CSA']-=1;s.validate()
        path=('Cairo','Paducah');north=eid(g,*path,'road',bar_at={'Cairo':False,'Paducah':True});south=eid(g,*path,'road',bar_at={'Cairo':True,'Paducah':False})
        self.assertNotEqual(north,south)
        control=lambda _w,n,_edge:{'Cairo':False,'Paducah':True}[n]
        p=prepare_division_move(s,g,'CSA',15,1,path,(north,))
        self.atomic(s,lambda:play_prepared_division(d,g,p,passage(g),naval_control=control),ValueError)
        p=prepare_division_move(s,g,'CSA',15,1,path,(south,));r=play_prepared_division(d,g,p,passage(g),naval_control=control)
        self.assertEqual(s.spaces['Paducah'].infantry['CSA'],1);self.assertEqual(s.spaces['Cairo'].infantry['CSA'],0)
        self.assertEqual(s.spaces['Cairo'].fort,'CSA');self.assertIsNone(s.spaces['Paducah'].pc)
        self.assertEqual([x['port'] for x in r.details['crossing_checks']],['Cairo'])
        # Published6.26B: PaducahCSAfort, noDoverfort givesDoveroverall
        # CumberlandUNCTrue butitswestTennessee crossingbarDUNCFalse.
        s,d,g=fixture('CSA');transfer(s,'CSA','Richmond','McKenzie')
        s.spaces['Dover, TN'].fort=None;s.spaces['Paducah'].fort='CSA';s.spaces['Paducah'].pc='CSA';s.validate()
        path=('McKenzie','Dover, TN');p=prepare_division_move(s,g,'CSA',15,1,path,ids(g,path))
        seen=[]
        def scoped_control(work,port,context):
            self.assertEqual(port,'Dover, TN');self.assertEqual(context['movement_from'],'McKenzie')
            self.assertEqual(context['movement_to'],'Dover, TN');self.assertEqual(context['crossed_endpoint'],'Dover, TN')
            self.assertEqual(context['crossing_direction'],'entry');self.assertTrue(context['blue_bar_at_endpoints'][port])
            self.assertEqual(work.spaces['Paducah'].fort,'CSA');self.assertIsNone(work.spaces['Dover, TN'].fort)
            seen.append(context['source_record_id']);return False
        r=play_prepared_division(d,g,p,passage(g),naval_control=scoped_control)
        self.assertEqual(seen,list(p.edge_ids));self.assertEqual(s.spaces['Dover, TN'].infantry['CSA'],2)
        self.assertEqual(r.details['crossing_checks'][0]['direction'],'entry')


    def test_1864_rail_completion_changes_bonus_without_erasing_road(self):
        path=('Meridian','Demopolis','Marion, AL','Selma','Montgomery','Greenville, AL','Pollard','Mobile')
        for turn in [9,10]:
            with self.subTest(turn=turn):
                s,d,g=fixture('CSA',turn=turn);transfer(s,'CSA','Richmond','Meridian');s.validate()
                edges=(eid(g,path[0],path[1],partition='west'),)+ids(g,path[1:],'rail')
                if turn==9:
                    self.atomic(s,lambda:prepare_division_move(s,g,'CSA',15,1,path,edges),ValueError)
                    short=prepare_division_move(s,g,'CSA',15,1,path[:2],edges[:1]);self.assertEqual(short.modes,('road',))
                else:
                    p=prepare_division_move(s,g,'CSA',15,1,path,edges);self.assertEqual(p.modes,('rail',)*7);self.assertEqual(p.movement_allowance,7)
                    play_prepared_division(d,g,p,passage(g));self.assertEqual(s.spaces['Mobile'].infantry['CSA'],2)

    def test_B_O_and_Northeast_Alabama_are_not_ordinary_Division_shortcuts(self):
        s,d,g=fixture();transfer(s,'USA','Cincinnati','Grafton');s.spaces['Grafton'].pc='USA';s.validate();path=('Grafton','Harpers Ferry')
        self.atomic(s,lambda:prepare_division_move(s,g,'USA',15,1,path,ids(g,path)))
        s,d,g=fixture('CSA',card=12);transfer(s,'CSA','Richmond','Jacksonville, AL');s.validate();path=('Jacksonville, AL','Decatur, AL')
        err=self.atomic(s,lambda:prepare_division_move(s,g,'CSA',12,1,path,ids(g,path)))
        self.assertIsInstance(err,RulesBlocked);self.assertEqual(err.subsystem,'division_special_connection')

    def test_real_source_fort_support_and_unsupported_Army_elimination(self):
        s,d,g=fixture();s.spaces['Williamsburg'].pc='USA';path=('Fort Monroe','Williamsburg')
        p=prepare_division_move(s,g,'USA',15,1,path,ids(g,path));play_prepared_division(d,g,p,passage(g))
        self.assertEqual(s.spaces['Fort Monroe'].infantry['USA'],0);self.assertEqual(s.generals['Butler']['space'],'Fort Monroe');self.assertIn('Butler',s.spaces['Fort Monroe'].generals)
        s,d,g=fixture();transfer(s,'USA','Washington, DC','Pittsburgh',4);s.validate();path=('Washington, DC','Baltimore')
        err=self.atomic(s,lambda:prepare_division_move(s,g,'USA',15,1,path,ids(g,path)))
        self.assertEqual(err.subsystem,'army_elimination')

    def test_unknown_responses_and_actual_adjacent_interceptor_are_not_ignored(self):
        s,d,g=fixture();path=('Cincinnati','Falmouth');p=prepare_division_move(s,g,'USA',15,1,path,ids(g,path))
        self.atomic(s,lambda:play_prepared_division(d,g,p))
        self.atomic(s,lambda:play_prepared_division(d,g,p,lambda *_:True))
        # A real still-held enemy card must block the no-response executor,
        # regardless of the unknown card's event identity.
        s.deck.discard.remove(1);s.hands['CSA']=[1];s.validate();p=prepare_division_move(s,g,'USA',15,1,path,ids(g,path))
        err=self.atomic(s,lambda:play_prepared_division(d,g,p,passage(g)));self.assertEqual(err.subsystem,'division_responses')
        # Actual Johnston in Winchester can intercept the entered Strasburg via
        # its printed ordinary road; a certificate cannot waive that battle.
        s,d,g=fixture();transfer(s,'USA','Cincinnati','Culpepper');s.spaces['Culpepper'].pc='USA';s.spaces['Strasburg'].pc='USA';s.validate();path=('Culpepper','Strasburg')
        p=prepare_division_move(s,g,'USA',15,1,path,ids(g,path));cert=passage(g)(s,p);self.assertIn('Winchester, VA',cert.eligible_interceptors)
        err=self.atomic(s,lambda:play_prepared_division(d,g,p,passage(g)));self.assertEqual(err.subsystem,'division_interception')

if __name__=='__main__':
    assert sha256((ROOT/'src/simulation/division_move.py').read_bytes()).hexdigest()==CODE,'ReviewedDivision source changed; re-review before receipt write'
    out=io.StringIO();result=unittest.TextTestRunner(stream=out,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(DivisionReview))
    paths=['src/simulation/division_move.py','tests/simulation/test_division_move.py','src/simulation/state.py','src/simulation/turns.py','src/simulation/graph.py','data/module_cards.json','data/simulation/map_east.json','data/simulation/map_center.json','data/simulation/map_west.json','evidence/simulation/division_move_review_assertions.py']
    receipt={'scope':'Eight independent constructed actualWorldState/source-map Division tests; not complete historical games, all legal moves or a general interception policy','tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'results':out.getvalue(),'reviewed_source_sha256':CODE,'source_hashes':{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},'full_games':0,'physical_trials':0}
    (ROOT/'evidence/simulation/division_move_review_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(out.getvalue());sys.exit(0 if result.wasSuccessful() else 1)
