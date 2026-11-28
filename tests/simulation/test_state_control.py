"""Exact state/SW boundary positions, not complete game simulations."""
import unittest
from src.simulation.state import new_1861_state,WorldState,RulesBlocked
from src.simulation.state_control import resolve_state_control,STATE_PARAMETERS,MISSISSIPPI_PORTS
from src.simulation.turns import TurnDriver
from src.simulation.state_control import register_state_control
from src.simulation.phases import resolve_weariness


def markers(s,state,side,n):
    rows=[x for x in s.spaces.values() if x.state==state]
    #Construct state-control positions; no source move/history claim.
    for x in rows[:n]:x.pc=side


def remove_mississippi_denials(s):
    for n in MISSISSIPPI_PORTS:
        space=s.spaces[n]
        if space.fort=='CSA':space.fort=None;s.available_forts['CSA']+=1
        if space.coastal_fort:space.pc='USA'
        space.naval_weapons={}


class StateControlContracts(unittest.TestCase):
    def test_exact_published_fourteen_threshold_and_sw_rows(self):
        self.assertEqual({n:(p['threshold'],p['sw']) for n,p in STATE_PARAMETERS.items()}, {
          'Missouri':(7,10),'Kentucky':(7,10),'West Virginia':(4,5),'Tennessee':(13,10),
          'Arkansas':(6,5),'Texas':(3,7),'Louisiana':(6,7),'Mississippi':(10,7),
          'Alabama':(9,7),'Georgia':(12,15),'Florida':(5,5),'North Carolina':(10,7),
          'South Carolina':(9,7),'Virginia':(14,15)})
        self.assertEqual(len(MISSISSIPPI_PORTS),24)

    def test_initial_step_has_no_state_or_sw_changes_and_known_river_denial(self):
        s=new_1861_state(1);s.phase='political_state'
        r=resolve_state_control(s)
        self.assertFalse(r.details['state_changes'])
        self.assertEqual(s.sw['USA']['value'],100)
        self.assertEqual(r.details['mississippi']['status'],'denied')

    def test_first_union_border_control_gains_only_own_value_and_records_history(self):
        s=new_1861_state(1);s.phase='political_state';markers(s,'West Virginia','USA',4)
        r=resolve_state_control(s)
        self.assertEqual(s.state_control['West Virginia'],'USA')
        self.assertEqual(s.border_first_control['West Virginia'],'USA')
        self.assertEqual(s.sw,{'USA':{'value':107,'direction':'+'},'CSA':{'value':100,'direction':'+'}})
        self.assertTrue(all(x.control=='USA' for x in s.spaces.values() if x.state=='West Virginia'))
        self.assertTrue(r.details['border_pc_changes'])

    def test_first_confederate_border_control_preserves_enemy_sp_and_forts(self):
        s=new_1861_state(1);s.phase='political_state'
        #SevenMOmarkers;StLouisUSAforce/markerremainsprotectedfromautomaticfill.
        rows=[x for x in s.spaces.values() if x.state=='Missouri' and x.name!='St. Louis']
        for x in rows[:7]:x.pc='CSA'
        resolve_state_control(s)
        self.assertEqual(s.state_control['Missouri'],'CSA')
        self.assertEqual(s.border_first_control['Missouri'],'CSA')
        self.assertEqual(s.control_of('St. Louis'),'USA')
        self.assertEqual(s.sw['CSA']['value'],110)
        self.assertEqual(s.sw['USA']['value'],100)

    def test_border_fill_does_not_place_pc_for_occupied_cavalry(self):
        s=new_1861_state(1);s.phase='political_state';markers(s,'West Virginia','USA',4)
        target='Charleston, WV';s.spaces[target].pc=None
        s.spaces['Pittsburgh'].infantry['USA']-=1
        s.generals['Pleasonton'].update(status='map',space=target,revealed=True)
        s.spaces[target].generals.append('Pleasonton');s.spaces[target].cavalry.append('Pleasonton')
        s.cavalry['Pleasonton']={'general':'Pleasonton','side':'USA','space':target,'sp':1}
        resolve_state_control(s)
        self.assertIsNone(s.spaces[target].pc)
        self.assertEqual(s.state_control['West Virginia'],'USA')

    def test_union_first_border_never_reverts_when_opponent_gets_markers(self):
        s=new_1861_state(1);s.phase='political_state'
        s.state_control['Kentucky']='USA';s.border_first_control['Kentucky']='USA'
        markers(s,'Kentucky','CSA',7)
        resolve_state_control(s)
        self.assertEqual(s.state_control['Kentucky'],'USA')
        self.assertEqual(s.sw['CSA']['value'],100) #NooriginalUnionstatepenaltyfromBorderState.

    def test_csa_first_later_union_conversion_gains_and_loses_value_without_refill(self):
        s=new_1861_state(1);s.phase='political_state'
        s.state_control['Missouri']='CSA';s.border_first_control['Missouri']='CSA'
        rows=[x for x in s.spaces.values() if x.state=='Missouri']
        for x in rows:x.pc='CSA'
        for x in rows[:7]:x.pc='USA'
        untouched=rows[-1].name
        resolve_state_control(s)
        self.assertEqual(s.state_control['Missouri'],'USA')
        self.assertEqual(s.border_first_control['Missouri'],'CSA')
        self.assertEqual(s.spaces[untouched].pc,'CSA')
        self.assertEqual(s.sw,{'USA':{'value':112,'direction':'+'},'CSA':{'value':87,'direction':'-'}})

    def test_original_csa_requires_threshold_and_resource_and_port_conditions(self):
        for resources,ports,expected in [(False,None,'CSA'),(None,False,'CSA'),(True,True,'USA')]:
            with self.subTest(resources=resources,ports=ports):
                s=new_1861_state(1);s.phase='political_state';markers(s,'Texas','USA',3)
                if resources is True:
                    s.spaces['Marshall'].resource_destroyed=True;s.destroyed_resources=['Marshall']
                resolve_state_control(s,resources_clear=lambda *_:resources,ports_closed=lambda *_:ports)
                self.assertEqual(s.state_control['Texas'],expected)
                self.assertEqual(s.sw['USA']['value'],100) #OnlyCSAlosesfororiginalstatecapture.
                self.assertEqual(s.sw['CSA']['value'],90 if expected=='USA' else 100)

    def test_predicate_cannot_ignore_a_known_undestroyed_resource(self):
        s=new_1861_state(1);s.phase='political_state';markers(s,'Texas','USA',3)
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_state_control(s,resources_clear=lambda *_:True,ports_closed=lambda *_:True)
        self.assertEqual(s.canonical_hash(),before)
        resolve_state_control(s,ports_closed=lambda *_:None)
        self.assertEqual(s.state_control['Texas'],'CSA') #KnownMarshallresourceprovesno conversion.

    def test_unknown_required_resource_or_port_status_rolls_back_border_bonus(self):
        s=new_1861_state(1);s.phase='political_state'
        markers(s,'West Virginia','USA',4);markers(s,'Texas','USA',3)
        s.spaces['Marshall'].resource_destroyed=True;s.destroyed_resources=['Marshall']
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_state_control(s,resources_clear=lambda *_:True,ports_closed=lambda *_:None)
        self.assertEqual(s.canonical_hash(),before)

    def test_original_csa_state_never_reverts_and_does_not_charge_again(self):
        s=new_1861_state(1);s.phase='political_state';s.state_control['Texas']='USA'
        resolve_state_control(s)
        self.assertEqual(s.state_control['Texas'],'USA')
        self.assertEqual(s.sw['CSA']['value'],100)

    def test_virginia_counts_each_union_shenandoah_space_twice(self):
        s=new_1861_state(1);s.phase='political_state'
        valley={'Winchester, VA','Staunton','Strasburg'}
        for n in valley:s.spaces[n].pc='USA'
        others=[x for x in s.spaces.values() if x.state=='Virginia' and x.name not in valley and x.control!='USA']
        #MonroeandHarpersstartUnion=2; valley3counts6; sixotherPCmakes14.
        for x in others[:6]:x.pc='USA'
        s.spaces['Richmond'].resource_destroyed=True;s.destroyed_resources=['Richmond']
        r=resolve_state_control(s,resources_clear=lambda *_:True,ports_closed=lambda *_:True)
        self.assertEqual(s.state_control['Virginia'],'USA')
        self.assertEqual(s.sw['CSA']['value'],82) #15loss+3direction.

    def test_original_union_three_pc_penalty_repeats_each_turn_not_border(self):
        s=new_1861_state(1);s.phase='political_state'
        for n in ['Uniontown','Johnstown','Lewistown']:s.spaces[n].pc='CSA'
        s.state_control['Kentucky']='USA';s.border_first_control['Kentucky']='USA'
        markers(s,'Kentucky','CSA',7)
        resolve_state_control(s)
        self.assertEqual(s.sw,{'USA':{'value':95,'direction':'-'},'CSA':{'value':105,'direction':'+'}})
        resolve_state_control(s)
        self.assertEqual(s.sw['USA']['value'],90)
        self.assertEqual(s.sw['CSA']['value'],110)

    def test_step_two_order_projects_known_fall_tail(self):
        for turn,step_value,direction in [(2,103,'+'),(3,101,'-')]:
            with self.subTest(turn=turn):
                s=new_1861_state(1);s.phase='political_state';s.turn=turn;s.sw['USA']={'value':104,'direction':'+'}
                markers(s,'West Virginia','USA',4)
                for n in ['Uniontown','Johnstown','Lewistown']:s.spaces[n].pc='CSA'
                resolve_state_control(s)
                self.assertEqual(s.sw['USA'],{'value':step_value,'direction':direction})
                if turn==3:
                    s.phase='political_weariness';resolve_weariness(s)
                    self.assertEqual(s.sw['USA'],{'value':96,'direction':'-'})

    def test_mississippi_requires_actual_positive_and_awards_only_once(self):
        s=new_1861_state(1);s.phase='political_state';remove_mississippi_denials(s)
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_state_control(s)
        self.assertEqual(s.canonical_hash(),before)
        with self.assertRaises(RulesBlocked):resolve_state_control(s,mississippi_control=lambda _:None)
        resolve_state_control(s,mississippi_control=lambda _:True)
        self.assertEqual(s.sw['USA']['value'],112)
        self.assertTrue(s.mississippi_bonus_awarded)
        resolve_state_control(s) #Nooracleorscoreagain.
        self.assertEqual(s.sw['USA']['value'],112)

    def test_hunley_and_torpedo_are_not_mississippi_control_denials(self):
        s=new_1861_state(1);s.phase='political_state';remove_mississippi_denials(s)
        s.spaces['New Orleans'].naval_weapons={'Hunley':'CSA','torpedo':'CSA'}
        resolve_state_control(s,mississippi_control=lambda _:True)
        self.assertTrue(s.mississippi_bonus_awarded)
        s2=new_1861_state(1);s2.phase='political_state';remove_mississippi_denials(s2)
        s2.spaces['New Orleans'].naval_weapons={'ironclad':'CSA'}
        def forbidden(_):raise AssertionError('Anactualironcladprovesdenialwithoutmissingoracle')
        resolve_state_control(s2,mississippi_control=forbidden)
        self.assertFalse(s2.mississippi_bonus_awarded)

    def test_actual_campaign_zero_after_step_two_stops_before_weariness(self):
        s=new_1861_state(1,'campaign');s.phase='political_state';s.sw['CSA']={'value':3,'direction':'-'}
        markers(s,'Texas','USA',3)
        s.spaces['Marshall'].resource_destroyed=True;s.destroyed_resources=['Marshall']
        d=TurnDriver(s)
        register_state_control(d,resources_clear=lambda *_:True,ports_closed=lambda *_:True)
        d.advance_phase()
        self.assertTrue(s.game_over);self.assertEqual(s.phase,'game_over')
        self.assertEqual(s.result['checkpoint'],'political_state')
        self.assertEqual(s.sw['CSA'],{'value':-4,'direction':'-'})

    def test_controlled_legacy_border_without_history_blocks_migration(self):
        raw=new_1861_state(1).to_dict();raw.pop('border_first_control')
        restored=WorldState.from_dict(raw)
        self.assertEqual(restored.border_first_control,{n:None for n in ['Missouri','Kentucky','West Virginia']})
        raw['state_control']['Kentucky']='USA'
        with self.assertRaises(RulesBlocked):WorldState.from_dict(raw)
        raw['border_first_control']={'Missouri':None,'Kentucky':'CSA','West Virginia':None}
        restored=WorldState.from_dict(raw)
        self.assertEqual(restored.border_first_control['Kentucky'],'CSA') #Explicitsourcehistory,notcurrentwinnerinference.


if __name__=='__main__':unittest.main(verbosity=2)
