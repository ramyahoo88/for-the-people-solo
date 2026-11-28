"""Rule witnesses for the new explicit board-event adapters; no game count."""
import random
import unittest
from dataclasses import replace

from src.simulation.board_events import (
    BoardEventContext, BOARD_EVENT_IDS, PRO_UNION_SPACES, prepare_board_event,
    play_board_event, play_prepared_board_event,
)
from src.simulation.graph import MapGraph
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.supply import SupplyResolver, SupplyResult
from src.simulation.turns import TurnDriver


GRAPH=MapGraph.load()


def fixture(number,side='USA',*,opponent=(),scenario='1861'):
    s=new_1861_state(13001,scenario)
    for name,node in GRAPH.nodes.items():
        s.spaces[name].resource_value=node['properties']['resource_value']
    s.deck.draw_pile.remove(number);s.hands[side].append(number)
    enemy='CSA' if side=='USA' else 'USA'
    for n in opponent:s.deck.draw_pile.remove(n);s.hands[enemy].append(n)
    s.phase='strategy';s.current_side=side
    s.validate()
    return s


def live_loc(s,side,name):
    return SupplyResolver(s,GRAPH).loc(side,name)


CTX=BoardEventContext(graph=GRAPH,loc=live_loc)


class BoardEventTests(unittest.TestCase):
    def test_barton_three_distinct_live_existing_forces(self):
        s=fixture(9);before=s.total_infantry('USA')
        r=play_board_event(TurnDriver(s),'USA',9,{'placements':['Washington, DC','Cincinnati','St. Louis']},CTX)
        self.assertEqual(s.total_infantry('USA'),before+3)
        self.assertEqual(len(r.details['loc_checks']),3)
        self.assertEqual(s.normal_round['USA'],1)
        self.assertIn(9,s.deck.discard)

    def test_barton_rejects_bootstrap_duplicate_and_unknown_loc(self):
        for choices,ctx,error in [
            ({'placements':['Washington, DC','Washington, DC','Cincinnati']},CTX,ValueError),
            ({'placements':['Washington, DC','Cincinnati','Baltimore']},CTX,ValueError),
            ({'placements':['Washington, DC','Cincinnati','St. Louis']},replace(CTX,loc=lambda *_:SupplyResult('unknown',(),None,'unproved')),RulesBlocked),
        ]:
            s=fixture(9);before=s.canonical_hash()
            with self.assertRaises(error):play_board_event(TurnDriver(s),'USA',9,choices,ctx)
            self.assertEqual(s.canonical_hash(),before)

    def test_dix_capital_does_not_invent_army_loc_requirement(self):
        s=fixture(10)
        play_board_event(TurnDriver(s),'USA',10,{'placements':['Washington, DC']*3})
        self.assertEqual(s.spaces['Washington, DC'].infantry['USA'],8)
        other=fixture(10)
        with self.assertRaises(ValueError):play_board_event(TurnDriver(other),'USA',10,{'placements':['Cincinnati']*3},CTX)

    def test_missouri_and_west_virginia_pc_exact_legal_envelopes(self):
        for number,targets in [(11,['St. Joseph','Lexington, MO','Jefferson City']),
                               (44,['Wheeling','Grafton','Parkersburg'])]:
            s=fixture(number)
            play_board_event(TurnDriver(s),'USA',number,{'targets':targets},CTX)
            self.assertTrue(all(s.control_of(n)=='USA' for n in targets))
            self.assertIn(number,s.deck.removed if number==44 else s.deck.discard)
        s=fixture(44);s.spaces['Grafton'].fort='CSA';s.available_forts['CSA']-=1
        before=s.canonical_hash()
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',44,{'targets':['Wheeling','Grafton','Parkersburg']},CTX)
        self.assertEqual(s.canonical_hash(),before) # Actual #44 face includes forts.

    def test_copperheads_ohio_pc_uses_no_extra_sw(self):
        s=fixture(2,'CSA');sw=s.sw.copy()
        play_board_event(TurnDriver(s),'CSA',2,{'branch':'pc','targets':['Sidney','Dayton']},CTX)
        self.assertEqual(s.control_of('Sidney'),'CSA');self.assertEqual(s.sw,sw)

    def test_guerrilla_removes_two_real_unoccupied_missouri_markers(self):
        s=fixture(13,'CSA')
        for n in ['Lexington, MO','Jefferson City']:s.spaces[n].pc='USA'
        play_board_event(TurnDriver(s),'CSA',13,{'targets':['Lexington, MO','Jefferson City']},CTX)
        self.assertIsNone(s.spaces['Lexington, MO'].pc)
        self.assertIsNone(s.spaces['Jefferson City'].control)

    def test_anarchy_removes_actual_enemy_and_compulsory_own(self):
        s=fixture(42,'CSA');s.spaces['Lexington, KY'].pc='USA';s.spaces['Frankfort'].pc='USA'
        before=s.canonical_hash()
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'CSA',42,{'targets':['Lexington, KY']},CTX)
        self.assertEqual(s.canonical_hash(),before)
        play_board_event(TurnDriver(s),'CSA',42,{'targets':['Lexington, KY','Frankfort'],'own_removal':'Columbus, KY'},CTX)
        self.assertIsNone(s.spaces['Columbus, KY'].pc)
        self.assertIsNone(s.spaces['Lexington, KY'].pc)
        self.assertIn(42,s.deck.removed)

    def test_anarchy_can_remove_three_enemy_markers_with_compulsory_own_removal(self):
        s=fixture(42,'CSA')
        targets=['Lexington, KY','Frankfort','Louisville']
        for name in targets:s.spaces[name].pc='USA'
        play_board_event(TurnDriver(s),'CSA',42,
            {'targets':targets,'own_removal':'Columbus, KY'},CTX)
        self.assertTrue(all(s.spaces[name].pc is None for name in targets))
        self.assertIsNone(s.spaces['Columbus, KY'].pc)
        self.assertIn(42,s.deck.removed)
        self.assertEqual(s.normal_round['CSA'],1)

    def test_crittenden_void_and_cannot_flip_original_confederate_pc(self):
        s=fixture(29);s.emancipation=True
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',29,{'targets':['Lexington, MO','Jefferson City']},CTX)
        s=fixture(29);s.spaces['Humboldt'].pc='CSA'
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',29,{'targets':['Humboldt','Lexington, MO']},CTX)

    def test_csa_quantrill_two_distinct_markers_excludes_st_louis(self):
        s=fixture(123,'CSA')
        play_board_event(TurnDriver(s),'CSA',123,{'targets':['Lexington, MO','Jefferson City']},CTX)
        self.assertEqual(s.spaces['Lexington, MO'].pc,'CSA');self.assertIn(123,s.deck.removed)
        s=fixture(123,'CSA');s.spaces['St. Louis'].infantry['USA']=0;s.spaces['St. Louis'].generals=[]
        s.generals['Fremont'].update(status='future',space=None)
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'CSA',123,{'targets':['St. Louis','Lexington, MO']},CTX)

    def test_pro_union_tennessee_uses_printed_unionist_properties(self):
        targets=[n for n,node in GRAPH.nodes.items() if node['state']=='Tennessee' and node['properties'].get('unionist_space')]
        self.assertGreaterEqual(len(targets),2)
        s=fixture(46)
        play_board_event(TurnDriver(s),'USA',46,{'targets':targets[:2]},CTX)
        self.assertTrue(all(s.spaces[n].pc=='USA' for n in targets[:2]))

    def test_all_four_open_runner_events_place_one_per_port(self):
        for number,count in [(17,3),(21,3),(23,2),(106,3)]:
            s=fixture(number,'CSA');before=s.total_infantry('CSA')
            ctx=replace(CTX,port_open=lambda state,n:n in {'Mobile','Savannah','Norfolk'})
            r=play_board_event(TurnDriver(s),'CSA',number,{'placements':['Mobile','Savannah','Norfolk'][:count]},ctx)
            self.assertEqual(s.total_infantry('CSA'),before+count)
            self.assertEqual(r.details['lost_unavailable_infantry'],0)

    def test_full_port_allocation_does_not_require_unused_negative_proofs(self):
        s=fixture(17,'CSA')
        ctx=replace(CTX,port_open=lambda state,n:True if n in {'Mobile','Savannah','Norfolk'} else None)
        play_board_event(TurnDriver(s),'CSA',17,{'placements':['Mobile','Savannah','Norfolk']},ctx)
        self.assertEqual(s.total_infantry('CSA'),16)

    def test_port_excess_lost_only_after_complete_actual_eligibility(self):
        s=fixture(17,'CSA');ctx=replace(CTX,port_open=lambda state,n:n=='Mobile')
        r=play_board_event(TurnDriver(s),'CSA',17,{'placements':['Mobile']},ctx)
        self.assertEqual(r.details['lost_unavailable_infantry'],2)
        s=fixture(17,'CSA');before=s.canonical_hash()
        ctx=replace(CTX,port_open=lambda state,n:True if n=='Mobile' else None)
        with self.assertRaises(RulesBlocked):play_board_event(TurnDriver(s),'CSA',17,{'placements':['Mobile']},ctx)
        self.assertEqual(s.canonical_hash(),before)

    def test_cotton_confederate_any_runner_port_can_be_closed(self):
        s=fixture(26,'CSA');s.spaces['Norfolk'].pc='USA' # no occupying enemy SP/fort at port.
        play_board_event(TurnDriver(s),'CSA',26,{'placements':['Norfolk','Savannah']},CTX)
        self.assertEqual(s.spaces['Norfolk'].infantry['CSA'],1);self.assertIn(26,s.deck.removed)

    def test_dormant_st_marks_is_not_a_runner_port(self):
        s=fixture(26,'CSA')
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'CSA',26,{'placements':['St. Marks','Savannah']},CTX)

    def test_gorgas_and_scientist_use_three_distinct_controlled_states(self):
        for number in [22,37]:
            s=fixture(number,'CSA')
            play_board_event(TurnDriver(s),'CSA',number,{'placements':['Richmond','Nashville','Little Rock']},CTX)
            self.assertEqual(s.total_infantry('CSA'),16)
            other=fixture(number,'CSA')
            with self.assertRaises(ValueError):play_board_event(TurnDriver(other),'CSA',number,{'placements':['Richmond','Petersburg','Nashville']},CTX)

    def test_tennessee_production_stays_in_one_legal_non_unionist_space(self):
        for number in [38,41]:
            s=fixture(number,'CSA')
            play_board_event(TurnDriver(s),'CSA',number,{'placements':['Nashville']*2},CTX)
            self.assertEqual(s.spaces['Nashville'].infantry['CSA'],3)
            other=fixture(number,'CSA')
            with self.assertRaises(ValueError):play_board_event(TurnDriver(other),'CSA',number,{'placements':['Nashville','Memphis']},CTX)

    def test_simple_no_loc_arrivals_retain_geography_and_real_quantity(self):
        for number,side,locations,where,total in [
            (28,'USA',['St. Louis'],'St. Louis',3),
            (30,'USA',['Baltimore']*3,'Baltimore',3),
            (33,'CSA',['Lexington, KY'],'Lexington, KY',1),
            (43,'USA',['Lexington, MO'],'Lexington, MO',1),
            (79,'CSA',['Little Rock'],'Little Rock',2),
            (118,'CSA',['Marshall']*2,'Marshall',2),
        ]:
            s=fixture(number,side)
            play_board_event(TurnDriver(s),side,number,{'placements':locations},CTX)
            self.assertEqual(s.spaces[where].infantry[side],total)

    def test_no_event_can_recruit_into_enemy_sp_or_enemy_fort(self):
        s=fixture(30);s.spaces['Baltimore'].infantry['CSA']=1
        before=s.canonical_hash()
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',30,{'placements':['Baltimore']*3},CTX)
        self.assertEqual(s.canonical_hash(),before)
        s=fixture(43)
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',43,{'placements':['New Madrid']},CTX) # CSA PC, not neutral.

    def test_volunteers_two_per_space_cap_and_five_real_sp(self):
        s=fixture(40)
        play_board_event(TurnDriver(s),'USA',40,{'placements':['Washington, DC']*2+['Cincinnati']*2+['St. Louis']},CTX)
        self.assertEqual(s.total_infantry('USA'),24)
        s=fixture(40)
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',40,{'placements':['Washington, DC']*3+['Cincinnati']*2},CTX)

    def test_recognition_needs_present_friendly_general_or_army(self):
        s=fixture(47,'CSA');s.spaces['Lexington, KY'].generals.append('Price');s.spaces['Fayetteville, AR'].generals.remove('Price');s.generals['Price']['space']='Lexington, KY'
        s.spaces['Lexington, KY'].infantry['CSA']=1
        play_board_event(TurnDriver(s),'CSA',47,{'placements':['Lexington, KY']*2},CTX)
        self.assertEqual(s.spaces['Lexington, KY'].infantry['CSA'],3)
        s=fixture(47,'CSA')
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'CSA',47,{'placements':['Lexington, KY']*2},CTX)

    def test_religious_revival_actual_sp_and_directional_sw_loss(self):
        s=fixture(80,'CSA')
        play_board_event(TurnDriver(s),'CSA',80,{'placements':['Richmond']*3},CTX)
        self.assertEqual(s.total_infantry('CSA'),16)
        self.assertEqual(s.sw['CSA'],{'value':94,'direction':'-'})

    def test_all_eight_source_pro_union_spaces_and_revival_exception(self):
        self.assertEqual(len(PRO_UNION_SPACES),8)
        self.assertTrue({'Morgantown','Greenville, SC','Spartanburg','Alston'}<=PRO_UNION_SPACES)
        for name in ['Alston','Spartanburg','Greenville, SC','Morgantown']:
            s=fixture(22,'CSA');before=s.canonical_hash()
            with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'CSA',22,{'placements':[name,'Nashville','Little Rock']},CTX)
            self.assertEqual(s.canonical_hash(),before)
        s=fixture(80,'CSA')
        # A positive ordinary land LOC to the current Richmond source exists.
        play_board_event(TurnDriver(s),'CSA',80,{'placements':['Alston']*3},CTX)
        self.assertEqual(s.spaces['Alston'].infantry['CSA'],3)

    def test_douglas_declared_actual_face_does_not_follow_relocated_capital(self):
        s=fixture(114);s.capitals['USA']='Baltimore'
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',114,{'placements':['Baltimore']*5},CTX)
        s=fixture(114);s.capitals['USA']='Baltimore'
        ctx=replace(CTX,card114_text_profile='physical_face_current_capital')
        r=play_board_event(TurnDriver(s),'USA',114,{'placements':['Baltimore']*5},ctx)
        self.assertEqual(s.spaces['Baltimore'].infantry['USA'],5)
        self.assertEqual(r.details['card114_text_profile'],'physical_face_current_capital')

    def test_dysentery_actual_enemy_infantry_loss_only(self):
        s=fixture(5)
        play_board_event(TurnDriver(s),'USA',5,{'losses':['Manassas'],'loss_selector_side':'USA'},CTX)
        self.assertEqual(s.spaces['Manassas'].infantry['CSA'],2)
        s=fixture(5)
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',5,{'losses':['Richmond'],'loss_selector_side':'USA'},CTX)

    def test_production_delay_distinct_losses_cannot_take_last_sp(self):
        s=fixture(20,'CSA')
        play_board_event(TurnDriver(s),'CSA',20,{'losses':['Washington, DC','Pittsburgh'],'loss_selector_side':'CSA'},CTX)
        self.assertEqual(s.total_infantry('USA'),17)
        s=fixture(20,'CSA')
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'CSA',20,{'losses':['Cincinnati','Pittsburgh'],'loss_selector_side':'CSA'},CTX)

    def test_contraband_union_chooses_and_is_void_after_emancipation(self):
        s=fixture(31)
        play_board_event(TurnDriver(s),'USA',31,{'losses':['Richmond','Little Rock'],'loss_selector_side':'USA'},CTX)
        self.assertEqual(s.total_infantry('CSA'),11);self.assertIn(31,s.deck.removed)
        s=fixture(31);s.emancipation=True
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',31,{'losses':['Richmond','Little Rock'],'loss_selector_side':'USA'},CTX)

    def test_draft_riots_exhausts_preferred_geography_and_union_chooses(self):
        s=fixture(39,'CSA')
        play_board_event(TurnDriver(s),'CSA',39,{'losses':['Pittsburgh']*2+['Philadelphia'],'loss_selector_side':'USA'},CTX)
        self.assertEqual(s.total_infantry('USA'),16)
        s=fixture(39,'CSA')
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'CSA',39,{'losses':['Cincinnati','Pittsburgh','Philadelphia'],'loss_selector_side':'USA'},CTX)
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'CSA',39,{'losses':['Washington, DC']*3,'loss_selector_side':'CSA'},CTX)

    def test_90_day_union_own_losses_allow_same_space(self):
        s=fixture(65,'CSA')
        play_board_event(TurnDriver(s),'CSA',65,{'losses':['Washington, DC']*3,'loss_selector_side':'USA'},CTX)
        self.assertEqual(s.spaces['Washington, DC'].infantry['USA'],2)

    def test_loss_selector_receives_only_choosers_public_view(self):
        s=fixture(65,'CSA',opponent=(64,));seen=[]
        def choose(view,number,affected,count):
            seen.append(view)
            self.assertEqual(view['own_hand'],[64]);self.assertNotIn('dice_rng_state',view)
            self.assertNotIn('hands',view)
            return ['Washington, DC']*3
        play_board_event(TurnDriver(s),'CSA',65,{},replace(CTX,loss_selector=choose))
        self.assertTrue(seen)

    def test_unhandled_general_organization_loss_rolls_back(self):
        s=fixture(65,'CSA');before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):play_board_event(TurnDriver(s),'CSA',65,{'losses':['Cincinnati','St. Louis','St. Louis'],'loss_selector_side':'USA'},CTX)
        self.assertEqual(s.canonical_hash(),before)

    def test_real_battle_consequence_helper_removes_zero_sp_army_before_fort_can_save_it(self):
        from src.simulation.battle import apply_force_loss
        s=fixture(65,'CSA');s.spaces['Washington, DC'].infantry['USA']=1
        ctx=replace(CTX,infantry_loss=apply_force_loss)
        r=play_board_event(TurnDriver(s),'CSA',65,{'losses':['Washington, DC','Cincinnati','Columbus, OH'],'loss_selector_side':'USA'},ctx)
        self.assertNotIn('Army of the Potomac',s.armies)
        self.assertEqual(s.spaces['Washington, DC'].fort,'USA')
        self.assertEqual(s.sw['USA'],{'value':90,'direction':'-'})
        self.assertEqual(s.generals['McDowell']['arrival_turn'],2)
        self.assertEqual(len(r.details['loss_consequences']),3)

    def test_two_csa_fort_events_consume_real_counters(self):
        for number in [24,109]:
            s=fixture(number,'CSA')
            play_board_event(TurnDriver(s),'CSA',number,{'targets':['Nashville','Little Rock']},CTX)
            self.assertEqual(s.available_forts['CSA'],1)
            self.assertEqual(sum(sp.fort=='CSA' for sp in s.spaces.values()),5)
            self.assertEqual(number in s.deck.removed,number==24)

    def test_washington_defenses_maximum_branch_and_two_space_range(self):
        s=fixture(113)
        play_board_event(TurnDriver(s),'USA',113,{'branch':'capital_three','targets':['Baltimore','Frederick','Annapolis']},CTX)
        self.assertEqual(s.available_forts['USA'],8)
        s=fixture(113)
        play_board_event(TurnDriver(s),'USA',113,{'branch':'any_two','targets':['Cincinnati','St. Louis']},CTX)
        self.assertEqual(s.available_forts['USA'],9)
        s=fixture(113)
        play_board_event(TurnDriver(s),'USA',113,{'branch':'any_two','targets':['Cincinnati']},CTX)
        self.assertEqual(s.available_forts['USA'],10)
        s=fixture(113)
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',113,{'branch':'any_two','targets':['Cincinnati','St. Louis','Baltimore']},CTX)

    def test_elite_physical_supply_and_army_assignment(self):
        for number in [34,35,36]:
            s=fixture(number)
            play_board_event(TurnDriver(s),'USA',number,{'army':'Army of the Potomac'},CTX)
            self.assertEqual(s.armies['Army of the Potomac']['elite'],1)
        s=fixture(34);s.armies['Army of the Potomac']['elite']=2
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',34,{'army':'Army of the Potomac'},CTX)

    def test_three_torpedoes_use_one_per_port_and_six_global_limit(self):
        s=fixture(51,'CSA')
        play_board_event(TurnDriver(s),'CSA',51,{'targets':['Mobile','Memphis','Nashville']},CTX)
        self.assertEqual(sum('torpedo' in sp.naval_weapons for sp in s.spaces.values()),3)
        s=fixture(51,'CSA')
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'CSA',51,{'targets':['Mobile']*3},CTX)

    def test_three_ironclad_cards_share_real_marker_pool(self):
        for number in [53,54,55]:
            s=fixture(number,'CSA')
            play_board_event(TurnDriver(s),'CSA',number,{'targets':['Fort Sumter']},CTX)
            self.assertEqual(s.spaces['Fort Sumter'].naval_weapons,{'ironclad':'CSA'})
        s=fixture(53,'CSA')
        for n in ['Fort Sumter','Mobile','Nashville']:s.spaces[n].naval_weapons['ironclad']='CSA'
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'CSA',53,{'targets':['Memphis']},CTX)

    def test_hunley_is_unique_and_monitor_removes_actual_ironclad_only(self):
        s=fixture(56,'CSA')
        play_board_event(TurnDriver(s),'CSA',56,{'targets':['Mobile']},CTX)
        self.assertEqual(s.spaces['Mobile'].naval_weapons['hunley'],'CSA')
        s=fixture(60);s.spaces['Mobile'].naval_weapons={'ironclad':'CSA','torpedo':'CSA'}
        play_board_event(TurnDriver(s),'USA',60,{'target':'Mobile'},CTX)
        self.assertEqual(s.spaces['Mobile'].naval_weapons,{'torpedo':'CSA'})

    def test_ship_island_core_ironclad_guard_and_real_capture_sw(self):
        for iron in [False,True]:
            s=fixture(61);name='Forts St. Philip/Jackson'
            if iron:s.spaces[name].naval_weapons['ironclad']='CSA'
            play_board_event(TurnDriver(s),'USA',61,{},CTX)
            self.assertEqual(s.blockade,1)
            self.assertEqual(s.control_of(name),'CSA' if iron else 'USA')
            self.assertEqual(s.sw['USA']['value'],100 if iron else 103)
            self.assertEqual(s.sw['CSA']['value'],100 if iron else 96)

    def test_foreign_intervention_exact_effects_no_bonus_sp_now(self):
        s=fixture(82,'CSA');s.sw['CSA']['value']=110;s.blockade=5
        before=s.total_infantry('USA')
        play_board_event(TurnDriver(s),'CSA',82,{},CTX)
        self.assertTrue(s.foreign_intervention);self.assertEqual(s.blockade,4)
        self.assertEqual(s.sw['USA'],{'value':90,'direction':'-'})
        self.assertEqual(s.total_infantry('USA'),before);self.assertIn(82,s.deck.removed)

    def test_emancipation_actual_qualification_losses_and_removal(self):
        s=fixture(81);s.ep_qualified_while_held=True
        play_board_event(TurnDriver(s),'USA',81,{'losses':['Richmond','Mobile','Little Rock'],'loss_selector_side':'CSA'},CTX)
        self.assertTrue(s.emancipation);self.assertEqual(s.total_infantry('CSA'),10)
        self.assertEqual(s.sw['CSA'],{'value':87,'direction':'-'})
        self.assertEqual(s.sw['USA'],{'value':95,'direction':'-'})
        self.assertIn(81,s.deck.removed)

    def test_instant_campaign_ending_precedes_later_ep_effects(self):
        s=fixture(81,scenario='campaign');s.ep_qualified_while_held=True;s.sw['CSA']={'value':10,'direction':'-'}
        r=play_board_event(TurnDriver(s),'USA',81,{},CTX)
        self.assertTrue(s.game_over);self.assertEqual(s.result['winner'],'USA')
        self.assertEqual(s.total_infantry('CSA'),13);self.assertEqual(s.sw['USA']['value'],100)
        self.assertTrue(r.details['terminal_before_later_effects'])

    def test_all_random_discard_identities_pay_and_do_not_roll_at_preparation(self):
        for number,side in [(25,'USA'),(27,'CSA'),(119,'USA'),(125,'USA')]:
            s=fixture(number,side,opponent=(64,65));before_rng=s.dice_rng_state
            plan=prepare_board_event(s,side,number,{},CTX)
            self.assertEqual(before_rng,s.dice_rng_state)
            r=play_prepared_board_event(TurnDriver(s),plan,CTX)
            enemy='CSA' if side=='USA' else 'USA'
            self.assertEqual(len(s.hands[enemy]),1)
            self.assertIn(r.details['random_hand_discard']['card'],s.deck.discard)
            self.assertEqual(s.normal_round[enemy],0)

    def test_forced_unqualified_special_reshuffles_without_event(self):
        s=fixture(25,opponent=(82,))
        play_board_event(TurnDriver(s),'USA',25,{},CTX)
        self.assertFalse(s.foreign_intervention);self.assertIn(82,s.deck.discard)
        self.assertTrue(s.deck.reshuffle_before_next_turn)

    def test_forced_qualified_special_event_resolves_real_card_once(self):
        s=fixture(25,opponent=(82,));s.sw['CSA']['value']=110
        r=play_board_event(TurnDriver(s),'USA',25,{},CTX)
        self.assertTrue(s.foreign_intervention);self.assertIn(82,s.deck.removed)
        self.assertEqual(s.normal_round,{'USA':1,'CSA':0})
        self.assertEqual(len([x for x in s.logs if x.get('kind')=='response']),1)
        self.assertTrue(r.details['random_hand_discard']['eligible_special_trigger'])

    def test_random_discard_qualified_ep_uses_csa_choice_and_rolls_back_missing_choice(self):
        s=fixture(25,opponent=(81,));s.ep_qualified_while_held=True
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):play_board_event(TurnDriver(s),'USA',25,{},CTX)
        self.assertEqual(s.canonical_hash(),before)
        def choose(view,number,affected,count):
            self.assertEqual(number,81);self.assertEqual(affected,'CSA')
            self.assertNotIn(25,view['own_hand'])
            return ['Richmond','Mobile','Little Rock']
        play_board_event(TurnDriver(s),'USA',25,{},replace(CTX,loss_selector=choose))
        self.assertTrue(s.emancipation);self.assertIn(81,s.deck.removed)
        self.assertEqual(s.total_infantry('CSA'),10)

    def test_stale_and_altered_prepared_plans_cannot_commit(self):
        s=fixture(28);plan=prepare_board_event(s,'USA',28,{'placements':['St. Louis']},CTX)
        s.blockade+=1
        with self.assertRaises(RulesBlocked):play_prepared_board_event(TurnDriver(s),plan,CTX)
        s=fixture(28);plan=prepare_board_event(s,'USA',28,{'placements':['St. Louis']},CTX)
        with self.assertRaises(RulesBlocked):play_prepared_board_event(TurnDriver(s),replace(plan,card_face_sha256='bad'),CTX)

    def test_query_mutation_unknown_choice_and_enemy_event_all_fail_atomic(self):
        s=fixture(9);before=s.canonical_hash()
        def evil(state,*_):state.blockade=3;return live_loc(state,'USA','Washington, DC')
        with self.assertRaises(RulesBlocked):play_board_event(TurnDriver(s),'USA',9,{'placements':['Washington, DC','Cincinnati','St. Louis']},replace(CTX,loc=evil))
        self.assertEqual(s.canonical_hash(),before)
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',9,{'placements':['Washington, DC','Cincinnati','St. Louis'],'die':6},CTX)
        s=fixture(17,'USA')
        with self.assertRaises(ValueError):play_board_event(TurnDriver(s),'USA',17,{'placements':['Mobile']},CTX)

    def test_clandestine_port_and_valley_effects_persist_without_resource_sw(self):
        s=fixture(117,'CSA')
        if not hasattr(s,'event_flags'):self.skipTest('Root state event flag field pending integration')
        play_board_event(TurnDriver(s),'CSA',117,{'placements':['St. Marks']*2,'fort':True},CTX)
        self.assertTrue(s.event_flags['st_marks_blockade_runner'])
        self.assertEqual(s.spaces['St. Marks'].infantry['CSA'],2)
        self.assertEqual(s.spaces['St. Marks'].fort,'CSA')
        s=fixture(126)
        for n in ['Winchester, VA','Staunton','Strasburg']:
            sp=s.spaces[n]
            for g in sp.generals:s.generals[g].update(status='future',space=None)
            sp.generals=[];sp.infantry['CSA']=0;sp.infantry['USA']=1
        old_sw=s.sw.copy()
        play_board_event(TurnDriver(s),'USA',126,{},CTX)
        self.assertTrue(s.event_flags['shenandoah_devastated'])
        self.assertEqual(s.sw,old_sw)
        self.assertTrue(all(s.spaces[n].resource_destroyed for n in ['Winchester, VA','Staunton','Strasburg']))


if __name__=='__main__':unittest.main()
