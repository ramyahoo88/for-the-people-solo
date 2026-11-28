import unittest
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver
from src.simulation.phases import resolve_weariness
from src.simulation.phase_actions import resolve_attrition_with_choices
from src.simulation.political_action import play_political_oc
from src.simulation.turns import TurnDriver


class PhaseActionTests(unittest.TestCase):
    def setUp(self):
        self.state=new_1861_state(1)

    def cavalry(self):
        s=self.state
        s.generals['Stuart'].update(status='map',space='Manassas',revealed=True)
        s.spaces['Manassas'].generals.append('Stuart');s.spaces['Manassas'].cavalry.append('Stuart')
        s.cavalry['Stuart']={'side':'CSA','sp':1,'general':'Stuart','space':'Manassas'}
        s.spaces['Manassas'].infantry['CSA']-=1
        s.validate()

    def test_mixed_force_pays_infantry_and_keeps_actual_cavalry(self):
        self.cavalry();s=self.state;s.phase='attrition'
        r=resolve_attrition_with_choices(s,lambda *_:True)
        row=next(x for x in r.details['losses'] if x['space']=='Manassas')
        self.assertEqual((row['initial_sp'],row['normal_loss'],row['final_sp']),(3,1,2))
        self.assertIn('Stuart',s.cavalry);self.assertEqual(s.spaces['Manassas'].infantry['CSA'],1)
        self.assertEqual(s.generals['Stuart']['status'],'map')

    def test_player_can_choose_present_cavalry_sp_with_real_return_delay(self):
        self.cavalry();s=self.state;s.phase='attrition'
        def pick(view,side,name,count):return ('Stuart',) if name=='Manassas' else ()
        resolve_attrition_with_choices(s,lambda *_:True,cavalry_selector=pick)
        self.assertNotIn('Stuart',s.cavalry);self.assertEqual(s.generals['Stuart']['status'],'returning')
        self.assertEqual(s.generals['Stuart']['return_turn'],4)
        self.assertEqual(s.cavalry_sp_return_track,[]) #SP lost, general was not killed.

    def test_real_valley_path_and_one_selected_force(self):
        s=self.state;s.phase='attrition';s.spaces['Manassas'].infantry['CSA']=4
        r=resolve_attrition_with_choices(s,lambda *_:False,valley_space='Manassas',valley_loc=lambda *_:True)
        row=next(x for x in r.details['losses'] if x['space']=='Manassas')
        self.assertEqual(row['normal_loss'],1);self.assertEqual(row['forage_loss'],0)
        self.assertTrue(r.details['valley_used'])

    def test_unselected_material_valley_branch_stops_atomic(self):
        s=self.state;s.phase='attrition';s.spaces['Manassas'].infantry['CSA']=4;before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_attrition_with_choices(s,lambda *_:False)
        self.assertEqual(s.canonical_hash(),before)

    def test_devastated_valley_no_longer_suppresses_forage(self):
        s=self.state;s.phase='attrition';s.spaces['Manassas'].infantry['CSA']=4
        s.event_flags['shenandoah_devastated']=True
        r=resolve_attrition_with_choices(s,lambda *_:False)
        row=next(x for x in r.details['losses'] if x['space']=='Manassas')
        self.assertEqual((row['normal_loss'],row['forage_loss'],row['final_sp']),(1,1,2))

    def test_pending_next_turn_fort_does_not_block_current_weariness(self):
        s=self.state;s.phase='political_weariness';s.turn=3
        s.spaces['Richmond'].fort=None;s.fort_return_track=[{'side':'CSA','return_turn':4}]
        s.validate();resolve_weariness(s)
        self.assertEqual(s.sw['USA']['value'],95)
        self.assertEqual(s.available_forts['CSA'],3)
        self.assertEqual(s.fort_return_track,[{'side':'CSA','return_turn':4}])

    def test_due_fort_counter_requires_actual_reinforcement_release(self):
        s=self.state;s.phase='political_weariness'
        s.spaces['Richmond'].fort=None;s.fort_return_track=[{'side':'CSA','return_turn':1}]
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_weariness(s)
        self.assertEqual(before,s.canonical_hash())

    def test_dover_supply_crossing_uses_exact_bar(self):
        s=self.state;g=MapGraph.load()
        e=next(e for e in g.edges if {e['a'],e['b']}=={'McKenzie','Dover, TN'} and 'rail' in e['modes'])
        class BarOracle:
            def naval_control(self,name):return False
            def crossed_bar_control(self,name,edge):return True
        result=SupplyResolver(s,g,BarOracle())._land_allowed('CSA','McKenzie','Dover, TN',e)
        self.assertFalse(result[0])

    def test_dover_whole_port_oracle_is_insufficient(self):
        s=self.state;g=MapGraph.load()
        e=next(e for e in g.edges if {e['a'],e['b']}=={'McKenzie','Dover, TN'} and 'rail' in e['modes'])
        result=SupplyResolver(s,g,lambda *_:False)._land_allowed('CSA','McKenzie','Dover, TN',e)
        self.assertIsNone(result[0])

    def test_defender_loc_excludes_approach_and_still_finds_other_path(self):
        s=self.state;g=MapGraph.load()
        resolver=SupplyResolver(s,g)
        result=resolver.loc('USA','Washington, DC',excluded_space='Philadelphia')
        self.assertEqual(result.status,'supplied');self.assertNotIn('Philadelphia',result.path)
        self.assertEqual(result.evidence['excluded_spaces'],['Philadelphia'])

    def test_valley_destination_loc_is_not_an_ultimate_supply_claim(self):
        s=self.state;g=MapGraph.load()
        result=SupplyResolver(s,g).loc_to('CSA','Manassas',('Winchester, VA',))
        self.assertEqual(result.status,'supplied');self.assertEqual(result.source,'Winchester, VA')
        self.assertFalse(result.evidence['ordinary_ultimate_supply_certified'])

    def test_real_oc_coastal_capture_qualifies_held_ep(self):
        s=self.state;s.phase='strategy';s.current_side='USA'
        for n in (15,81):s.deck.draw_pile.remove(n);s.hands['USA'].append(n)
        s.spaces['Fort Fisher'].infantry['USA']=1
        resolver=lambda w,side,name:SupplyResolver(w,MapGraph.load()).loc(side,name)
        play_political_oc(TurnDriver(s),'USA',15,('Fort Fisher',),resolver)
        self.assertEqual(s.control_of('Fort Fisher'),'USA');self.assertTrue(s.ep_qualified_while_held)
        self.assertEqual(s.hands['USA'],[81])

    def test_fort_capture_does_not_qualify_ep_drawn_later(self):
        s=self.state;s.phase='strategy';s.current_side='USA'
        s.deck.draw_pile.remove(15);s.hands['USA'].append(15)
        s.spaces['Fort Fisher'].infantry['USA']=1
        resolver=lambda w,side,name:SupplyResolver(w,MapGraph.load()).loc(side,name)
        play_political_oc(TurnDriver(s),'USA',15,('Fort Fisher',),resolver)
        self.assertFalse(s.ep_qualified_while_held)


if __name__=='__main__':unittest.main()
