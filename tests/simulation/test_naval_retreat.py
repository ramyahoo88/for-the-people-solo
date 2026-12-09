"""Actual7.62 priorities and transactions in controlled board positions."""
import unittest

from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.naval_retreat import naval_retreat_choices, execute_naval_retreat
from src.simulation.supply import SupplyResolver, SupplyResult
from src.simulation.battle import defending_formation


G=MapGraph.load()


def actual_loc(state,side,name):
    return SupplyResolver(state,G,NavalResolver(state,G)).loc(side,name)


def position():
    state=new_1861_state(762)
    for n,v in G.nodes.items():
        state.spaces[n].resource_value=v['properties']['resource_value']
    return state


def move_starting_army(state,to='Urbanna',infantry=None):
    if infantry is not None:
        state.spaces['Washington, DC'].infantry['USA']=infantry
    amount=state.spaces['Washington, DC'].infantry['USA']
    state.spaces['Washington, DC'].infantry['USA']=0
    state.spaces['Washington, DC'].army=None
    state.spaces['Washington, DC'].generals.remove('McDowell')
    state.spaces[to].infantry['USA']=amount
    state.spaces[to].generals.append('McDowell')
    state.spaces[to].army='Army of the Potomac'
    state.generals['McDowell']['space']=to
    state.armies['Army of the Potomac']['space']=to
    state.validate()
    return defending_formation(state,'USA',to)


class NavalRetreatTests(unittest.TestCase):
    def test_coastal_retreat_destinations_are_supplied_original_union_ports(self):
        s=position();choices=naval_retreat_choices(s,G,'USA','Fort Monroe','Williamsburg',actual_loc)
        self.assertEqual({c.destination for c in choices.candidates},
            {'Annapolis','Atlantic City','Baltimore','Dover, DE','Philadelphia','Washington, DC','Wilmington, DE'})
        self.assertTrue(all(c.naval and c.has_loc and c.priority==1 and c.chooser=='USA' for c in choices.candidates))
        self.assertNotIn('Fort Monroe',{c.destination for c in choices.candidates})
        choices.validate_for(s,'USA','Fort Monroe','Williamsburg')

    def test_border_and_converted_states_do_not_become_original_union(self):
        s=position()
        s.spaces['Wheeling'].pc='USA'
        s.state_control['West Virginia']='USA'
        s.border_first_control['West Virginia']='USA'
        choices=naval_retreat_choices(s,G,'USA','Cairo','Ironton',actual_loc)
        names={c.destination for c in choices.candidates}
        self.assertIn('Alton',names)
        self.assertNotIn('St. Louis',names)
        self.assertNotIn('Wheeling',names)
        self.assertNotIn('Paducah',names)

    def test_enemy_pc_origin_may_retreat_to_original_union_port(self):
        s=position();f=move_starting_army(s)
        self.assertEqual(s.control_of('Urbanna'),'CSA')
        choices=naval_retreat_choices(s,G,'USA','Urbanna','Williamsburg',actual_loc)
        target=next(c for c in choices.candidates if c.destination=='Annapolis')
        cards=s.deck.to_dict();rounds=dict(s.normal_round);rng=s.dice_rng_state
        result=execute_naval_retreat(s,G,f,'Urbanna','Williamsburg',target,actual_loc)
        self.assertEqual(result['destination'],'Annapolis')
        self.assertEqual(s.spaces['Annapolis'].infantry['USA'],5)
        self.assertEqual(s.spaces['Urbanna'].infantry['USA'],0)
        self.assertEqual(s.generals['McDowell']['space'],'Annapolis')
        self.assertEqual(s.armies['Army of the Potomac']['space'],'Annapolis')
        self.assertEqual(s.deck.to_dict(),cards)
        self.assertEqual(s.normal_round,rounds)
        self.assertEqual(s.dice_rng_state,rng)
        self.assertEqual(s.control_of('Urbanna'),'CSA')
        self.assertEqual(result['additional_loss'],0)

    def test_whole_army_retreat_has_no_normal_three_sp_naval_move_cap(self):
        s=position();f=move_starting_army(s,infantry=16)
        choices=naval_retreat_choices(s,G,'USA','Urbanna','Williamsburg',actual_loc)
        target=next(c for c in choices.candidates if c.destination=='Annapolis')
        execute_naval_retreat(s,G,f,'Urbanna','Williamsburg',target,actual_loc)
        self.assertEqual(s.spaces['Annapolis'].infantry['USA'],16)
        self.assertEqual(s.generals['McDowell']['space'],'Annapolis')
        s.validate()

    def test_a_retreat_over_the_general_limit_sheds_generals_instead_of_failing(self):
        # A retreat into a friendly stack can break the 5.34 general limit;
        # 7.6 repairs that after the retreat, by sea as by land.
        from src.simulation.phase_actions import choose_excess_generals
        s=position()
        spare,seen=[],set()
        for g,x in sorted(s.generals.items()):
            if x['side']=='USA' and not x['cavalry'] and not x.get('space') and x['political'] not in seen and len(spare)<4:
                spare.append(g);seen.add(x['political'])
        for g,where in zip(spare,('Urbanna','Urbanna','Annapolis','Annapolis')):
            s.generals[g].update(status='map',space=where,revealed=True)
            s.spaces[where].generals.append(g)
        s.spaces['Urbanna'].infantry['USA']=1
        s.spaces['Annapolis'].infantry['USA']=1
        s.validate()
        f=defending_formation(s,'USA','Urbanna')
        choices=naval_retreat_choices(s,G,'USA','Urbanna','Williamsburg',actual_loc)
        target=next(c for c in choices.candidates if c.destination=='Annapolis')
        execute_naval_retreat(s,G,f,'Urbanna','Williamsburg',target,actual_loc,
                              context={'choose_excess_generals':choose_excess_generals})
        self.assertEqual(s.spaces['Annapolis'].infantry['USA'],2)
        self.assertEqual(len(s.spaces['Annapolis'].generals),3)
        s.validate()

    def test_a_force_over_its_general_limit_after_casualties_can_retreat_by_sea(self):
        # Mid-battle, a defeated Corps can hold more generals than its SP allow
        # (5.34); the retreat menu and the retreat itself come before 7.6.
        from src.simulation.phase_actions import choose_excess_generals
        s=position()
        spare,seen=[],set()
        for g,x in sorted(s.generals.items()):
            if x['side']=='USA' and not x['cavalry'] and not x.get('space') and x['political'] not in seen and len(spare)<3:
                spare.append(g);seen.add(x['political'])
        for g in spare:
            s.generals[g].update(status='map',space='Urbanna',revealed=True)
            s.spaces['Urbanna'].generals.append(g)
        s.spaces['Urbanna'].infantry['USA']=1
        with self.assertRaises(ValueError):
            s.validate()
        f=defending_formation(s,'USA','Urbanna')
        choices=naval_retreat_choices(s,G,'USA','Urbanna','Williamsburg',actual_loc)
        target=next(c for c in choices.candidates if c.destination=='Annapolis')
        execute_naval_retreat(s,G,f,'Urbanna','Williamsburg',target,actual_loc,
                              context={'choose_excess_generals':choose_excess_generals})
        self.assertEqual(len(s.spaces['Annapolis'].generals),2)
        s.validate()

    def test_force_cannot_choose_to_leave_sp_or_generals_behind(self):
        s=position();f=move_starting_army(s)
        choices=naval_retreat_choices(s,G,'USA','Urbanna','Williamsburg',actual_loc)
        target=next(c for c in choices.candidates if c.destination=='Annapolis')
        before=s.to_dict();f['infantry']=3
        with self.assertRaises(ValueError):
            execute_naval_retreat(s,G,f,'Urbanna','Williamsburg',target,actual_loc)
        self.assertEqual(s.to_dict(),before)

    def test_attacker_approach_and_hostile_destinations_are_excluded(self):
        s=position();s.spaces['Baltimore'].pc='CSA'
        choices=naval_retreat_choices(s,G,'USA','Fort Monroe','Annapolis',actual_loc)
        names={c.destination for c in choices.candidates}
        self.assertNotIn('Annapolis',names)
        self.assertNotIn('Baltimore',names)

    def test_naval_retreat_cannot_run_dover_fort_or_pass_ironclad(self):
        s=position();s.spaces['Nashville'].infantry['CSA']=0
        s.generals['A. Johnston'].update(status='future',space=None)
        s.spaces['Nashville'].generals=[]
        s.spaces['Nashville'].infantry['USA']=2
        choices=naval_retreat_choices(s,G,'USA','Nashville','Murfreesboro',actual_loc)
        self.assertEqual(choices.candidates,())
        s.spaces['Dover, TN'].fort=None;s.available_forts['CSA']+=1
        choices=naval_retreat_choices(s,G,'USA','Nashville','Murfreesboro',actual_loc)
        self.assertIn('Cairo',{c.destination for c in choices.candidates})
        s.spaces['Dover, TN'].naval_weapons={'ironclad':'CSA'}
        self.assertEqual(naval_retreat_choices(s,G,'USA','Nashville','Murfreesboro',actual_loc).candidates,())

    def test_path_can_pass_enemy_pc_only_where_union_naval_control_exists(self):
        s=position();s.spaces['St. Louis'].pc='CSA'
        choices=naval_retreat_choices(s,G,'USA','Cairo','Ironton',actual_loc)
        self.assertIn('Alton',{c.destination for c in choices.candidates})
        s.spaces['St. Louis'].fort='CSA';s.available_forts['CSA']-=1
        choices=naval_retreat_choices(s,G,'USA','Cairo','Ironton',actual_loc)
        self.assertNotIn('Alton',{c.destination for c in choices.candidates})

    def test_unknown_reachable_destination_supply_cannot_be_called_empty_or_complete(self):
        s=position();before=s.to_dict()
        def unknown(state,side,name):
            return SupplyResult('unknown',(),None,'unproved') if name=='Annapolis' else actual_loc(state,side,name)
        with self.assertRaises(RulesBlocked) as error:
            naval_retreat_choices(s,G,'USA','Fort Monroe','Williamsburg',unknown)
        self.assertEqual(error.exception.subsystem,'naval_retreat_options')
        self.assertEqual(s.to_dict(),before)

    def test_no_confederate_ordinary_naval_retreat_and_no_nonport_naval_option(self):
        s=position()
        self.assertEqual(naval_retreat_choices(s,G,'CSA','Nashville','Murfreesboro',actual_loc).candidates,())
        self.assertEqual(naval_retreat_choices(s,G,'USA','Frederick','Manassas',actual_loc).candidates,())

    def test_mutating_supply_query_is_detected(self):
        s=position()
        before=s.to_dict()
        def bad(state,*args):
            state.blockade=1
            return SupplyResult('supplied',('Annapolis',),'Annapolis','forged mutation')
        with self.assertRaises(RulesBlocked):
            naval_retreat_choices(s,G,'USA','Fort Monroe','Williamsburg',bad)
        self.assertEqual(s.to_dict(),before)


if __name__=='__main__':
    unittest.main()
