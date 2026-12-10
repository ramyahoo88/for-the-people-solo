import unittest
from copy import deepcopy

from src.simulation.administration import (
    play_relieve_commander, force_capital_flight, resolve_capital_relocation,
    resolve_turn_end,
)
from src.simulation.state import new_1861_state, RulesBlocked, WorldState
from src.simulation.turns import TurnDriver
from src.simulation.runner import attach_known_map_properties
from src.simulation.graph import MapGraph
from src.simulation.victory import ScoringAmbiguity


def place(state,name,space):
    old=state.generals[name].get('space')
    if old is not None:
        state.spaces[old].generals.remove(name)
    state.generals[name].update(space=space,status='map',revealed=True)
    state.spaces[space].generals.append(name)


def own_card(state,side,number):
    for cards in [state.deck.draw_pile,state.deck.discard,state.deck.removed,*state.hands.values()]:
        if number in cards:cards.remove(number)
    state.hands[side].append(number)
    state.phase='strategy';state.current_side=side


class AdministrationTests(unittest.TestCase):
    def setup_relief(self):
        state=new_1861_state(1)
        own_card(state,'USA',58)
        place(state,'McClellan','Washington, DC')
        state.armies['Army of the Potomac']['subordinates']=['McClellan']
        state.validate()
        return state

    def test_official_summer_relief_pays_full_six_after_medium_loss(self):
        state=self.setup_relief();state.sw['USA']={'value':96,'direction':'-'}
        state.logs.append({'kind':'battle','size':'medium','winner':'CSA','attacker_side':'USA',
                           'armies':{'USA':'Army of the Potomac'},'owning_normal_round':{'USA':2}})
        state.normal_round['USA']=2
        r=play_relieve_commander(TurnDriver(state),'USA',58,'Army of the Potomac','McClellan')
        self.assertEqual(state.sw['USA'],{'value':90,'direction':'-'})
        self.assertEqual(state.generals['McDowell']['status'],'returning')
        self.assertEqual(state.generals['McDowell']['return_turn'],2)
        self.assertEqual(state.armies['Army of the Potomac']['commander'],'McClellan')
        self.assertEqual(state.normal_round['USA'],3)
        self.assertIn(58,state.deck.discard)
        self.assertFalse(r.details['large_defeat_discount'])

    def test_large_own_last_round_half_rounded_up(self):
        state=self.setup_relief();state.generals['McDowell']['political']=5
        state.normal_round['USA']=1
        state.logs.append({'kind':'battle','size':'large','winner':'CSA','attacker_side':'USA',
                           'armies':{'USA':'Army of the Potomac'},'owning_normal_round':{'USA':1}})
        r=play_relieve_commander(TurnDriver(state),'USA',58,'Army of the Potomac','McClellan')
        self.assertTrue(r.details['large_defeat_discount']);self.assertEqual(state.sw['USA']['value'],97)

    def test_defending_on_enemy_turn_earns_no_discount(self):
        state=self.setup_relief();state.normal_round['USA']=1
        state.logs.append({'kind':'battle','size':'large','winner':'CSA','attacker_side':'CSA',
                           'armies':{'USA':'Army of the Potomac'},'owning_normal_round':{'USA':1}})
        r=play_relieve_commander(TurnDriver(state),'USA',58,'Army of the Potomac','McClellan')
        self.assertFalse(r.details['large_defeat_discount']);self.assertEqual(state.sw['USA']['value'],94)

    def test_old_defeat_no_longer_discounted_after_own_round(self):
        state=self.setup_relief();state.normal_round['USA']=2
        state.logs.append({'kind':'battle','size':'large','winner':'CSA','attacker_side':'USA',
                           'armies':{'USA':'Army of the Potomac'},'owning_normal_round':{'USA':1}})
        r=play_relieve_commander(TurnDriver(state),'USA',58,'Army of the Potomac','McClellan')
        self.assertFalse(r.details['large_defeat_discount'])

    def test_previous_turn_last_own_round_discount_survives_deal_reset(self):
        state=self.setup_relief();state.turn=2;state.normal_round['USA']=0
        state.logs.extend([
            {'kind':'battle','turn':1,'size':'large','winner':'CSA','attacker_side':'USA',
             'armies':{'USA':'Army of the Potomac'},'owning_normal_round':{'USA':4}},
            {'kind':'normal','turn':1,'side':'USA','normal_round':4},
        ])
        r=play_relieve_commander(TurnDriver(state),'USA',58,'Army of the Potomac','McClellan')
        self.assertTrue(r.details['large_defeat_discount']);self.assertEqual(state.sw['USA']['value'],97)

    def test_subsequent_enemy_turn_defeat_does_not_erase_own_round_discount(self):
        state=self.setup_relief();state.normal_round['USA']=1
        state.logs.extend([
            {'kind':'battle','turn':1,'size':'large','winner':'CSA','attacker_side':'USA',
             'armies':{'USA':'Army of the Potomac'},'owning_normal_round':{'USA':1}},
            {'kind':'battle','turn':1,'size':'large','winner':'CSA','attacker_side':'CSA',
             'armies':{'USA':'Army of the Potomac'},'owning_normal_round':{'USA':1}},
        ])
        r=play_relieve_commander(TurnDriver(state),'USA',58,'Army of the Potomac','McClellan')
        self.assertTrue(r.details['large_defeat_discount'])

    def test_official_fremont_grant_bypass_penalty_ten(self):
        state=self.setup_relief()
        place(state,'Fremont','Washington, DC');place(state,'Grant','Washington, DC');place(state,'Butler','Washington, DC')
        # Recreate the printed5.61 example: Fremont commands; McDowell absent.
        state.spaces['Washington, DC'].generals.remove('McDowell')
        state.generals['McDowell'].update(space=None,status='removed')
        state.armies['Army of the Potomac'].update(commander='Fremont',subordinates=['McClellan','Butler','Grant'])
        state.validate()
        r=play_relieve_commander(TurnDriver(state),'USA',58,'Army of the Potomac','Grant',disposition='remove')
        self.assertEqual(state.sw['USA']['value'],90)
        self.assertEqual(r.details['bypassed_generals'],('McClellan',))
        self.assertEqual(state.generals['Fremont']['status'],'removed')

    def test_unpaid_relief_atomic(self):
        state=self.setup_relief();before=state.canonical_hash()
        with self.assertRaises(ValueError):play_relieve_commander(TurnDriver(state),'USA',1,'Army of the Potomac','McClellan')
        self.assertEqual(before,state.canonical_hash())

    def test_transfer_needs_a_second_army_and_its_services(self):
        state=self.setup_relief();before=state.canonical_hash()
        with self.assertRaises(ValueError):play_relieve_commander(TurnDriver(state),'USA',58,'Army of the Potomac','McClellan',disposition='transfer')
        with self.assertRaises(RulesBlocked):play_relieve_commander(TurnDriver(state),'USA',58,'Army of the Potomac','McClellan',
                                                                    disposition='transfer',transfer_chain=('Army of the Shenandoah',))
        self.assertEqual(before,state.canonical_hash())

    def test_transfer_relief_places_the_relieved_commander_in_a_second_army(self):
        from src.simulation.services import RulesServices
        state=self.setup_relief()
        place(state,'Banks','Baltimore');place(state,'Hooker','Baltimore')
        state.spaces['Baltimore'].infantry['USA']=3
        state.spaces['Baltimore'].army='Army of the Shenandoah'
        state.armies['Army of the Shenandoah']={'side':'USA','space':'Baltimore','commander':'Banks',
                                                'subordinates':['Hooker'],'cavalry':[],'elite':0}
        state.validate()
        services=RulesServices(state,MapGraph.load(),local_connectivity_complete=True)
        sw=state.sw['USA']['value']
        cost=state.generals['McDowell']['political']+state.generals['Banks']['political']
        bypass=2*sum(state.generals[g]['political']>state.generals['McDowell']['political'] for g in ('Hooker',))
        r=play_relieve_commander(TurnDriver(state),'USA',58,'Army of the Potomac','McClellan',disposition='transfer',
                                 transfer_chain=('Army of the Shenandoah',),final_disposition='demote',
                                 supply=services.supply,connected=services.connected)
        self.assertEqual(state.armies['Army of the Potomac']['commander'],'McClellan')
        self.assertEqual(state.armies['Army of the Shenandoah']['commander'],'McDowell')
        self.assertIn('McDowell',state.spaces['Baltimore'].generals)
        self.assertEqual(state.generals['Banks']['status'],'returning')
        self.assertEqual(state.sw['USA']['value'],sw-cost-bypass)
        self.assertEqual(len(r.details['chain']),2)

    def test_relief_clears_obsolete_second_in_command_designation(self):
        state=self.setup_relief()
        state.armies['Army of the Potomac']['second_in_command']='McClellan'
        play_relieve_commander(TurnDriver(state),'USA',58,'Army of the Potomac','McClellan')
        self.assertNotIn('second_in_command',state.armies['Army of the Potomac'])

    def test_army_markers_and_killed_cavalry_returns_roundtrip(self):
        state=new_1861_state(1)
        state.army_return_track=[{'name':'Army of Tennessee','side':'CSA','return_turn':2,'cause':'battle'}]
        state.cavalry_sp_return_track=[{'side':'CSA','return_turn':2,'cause':'Stuart killed'}]
        self.assertEqual(WorldState.from_dict(state.to_dict()).to_dict(),state.to_dict())
        state.army_return_track.append(deepcopy(state.army_return_track[0]))
        with self.assertRaises(ValueError):state.validate()

    def test_capital_capture_requires_real_enemy_occupancy(self):
        state=new_1861_state(1);before=state.canonical_hash()
        with self.assertRaises(ValueError):force_capital_flight(state,'CSA',captured_space='Richmond')
        self.assertEqual(state.canonical_hash(),before)

    def test_captured_csa_capital_flight_penalty_with_change_of_fortunes(self):
        state=new_1861_state(1);state.spaces['Richmond'].infantry={'USA':2,'CSA':0}
        force_capital_flight(state,'CSA',captured_space='Richmond')
        self.assertIsNone(state.capitals['CSA']);self.assertEqual(state.sw['CSA'],{'value':82,'direction':'-'})

    def test_capture_in_campaign_can_end_at_actual_effect(self):
        state=new_1861_state(1,'campaign');state.phase='strategy';state.current_side='USA'
        state.sw['CSA']={'value':12,'direction':'-'}
        state.spaces['Richmond'].infantry={'USA':2,'CSA':0}
        force_capital_flight(state,'CSA',captured_space='Richmond')
        state.validate();self.assertTrue(state.game_over);self.assertEqual(state.result['winner'],'USA')

    def test_no_voluntary_capital_relocation(self):
        state=new_1861_state(1);state.phase='capital_relocation';before=state.canonical_hash()
        with self.assertRaises(ValueError):resolve_capital_relocation(state,lambda *_:True,{'USA':'Philadelphia'})
        self.assertEqual(state.canonical_hash(),before)

    def test_replacement_usa_designated_vs_nondesignated(self):
        for target,expected in [('Philadelphia',100),('Pittsburgh',90)]:
            state=new_1861_state(1);state.phase='capital_relocation';state.capitals['USA']=None
            resolve_capital_relocation(state,lambda *_:True,{'USA':target})
            self.assertEqual(state.capitals['USA'],target);self.assertEqual(state.sw['USA']['value'],expected)

    def test_border_space_not_original_home_replacement(self):
        state=new_1861_state(1);state.phase='capital_relocation';state.capitals['USA']=None;state.spaces['Louisville'].pc='USA'
        with self.assertRaises(ValueError):resolve_capital_relocation(state,lambda *_:True,{'USA':'Louisville'})

    def test_unknown_loc_not_legal_capital_site(self):
        state=new_1861_state(1);state.phase='capital_relocation';state.capitals['USA']=None;before=state.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_capital_relocation(state,lambda *_:None,{'USA':'Philadelphia'})
        self.assertEqual(state.canonical_hash(),before)

    def test_csa_resource_and_port_identity_avoid_extra_penalty(self):
        for target,expected in [('Atlanta',100),('Mobile',100),('Weldon',87)]:
            state=new_1861_state(1);attach_known_map_properties(state,MapGraph.load())
            state.phase='capital_relocation';state.capitals['CSA']=None
            resolve_capital_relocation(state,lambda *_:True,{'CSA':target})
            self.assertEqual(state.sw['CSA']['value'],expected)

    def test_1861_scoring_actual_fall_only_and_true_draw(self):
        state=new_1861_state(1);state.phase='turn_end'
        resolve_turn_end(state);self.assertFalse(state.game_over)
        state.turn=3
        resolve_turn_end(state);self.assertTrue(state.game_over);self.assertEqual(state.result['winner'],'DRAW')

    def test_1861_simultaneous_conditions_block_atomic(self):
        state=new_1861_state(1);state.phase='turn_end';state.turn=3
        state.sw['USA']['value']=84;state.sw['CSA']['value']=79;before=state.canonical_hash()
        with self.assertRaises(ScoringAmbiguity):resolve_turn_end(state)
        self.assertEqual(state.canonical_hash(),before)

    def test_own_special_eligibility_does_not_reveal_opposing_ep(self):
        state=new_1861_state(1);own_card(state,'CSA',81);state.ep_qualified_while_held=True
        self.assertFalse(state.public_view('USA')['own_special_eligibility']['81'])
        self.assertTrue(state.public_view('CSA')['own_special_eligibility']['81'])
        self.assertNotIn('ep_qualified_while_held',state.public_view('USA'))

    def test_event_flags_public_and_no_rng_exposure(self):
        state=new_1861_state(1);state.event_flags['st_marks_blockade_runner']=True
        view=state.public_view('USA')
        self.assertTrue(view['event_flags']['st_marks_blockade_runner'])
        self.assertNotIn('dice_rng_state',view);self.assertNotIn('general_rng_state',view)


if __name__=='__main__':unittest.main()
