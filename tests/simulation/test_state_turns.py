"""Source-grounded setup, card-cycle and sequencing contracts; no game claims."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.simulation.state import (new_1861_state, WorldState, StrategyDeck, RulesBlocked,
    configure_general_pool, place_general_blind, reveal_generals)
from src.simulation.turns import (TurnDriver, CardAuthorization, EffectReceipt,
    hand_size, reinforcement_schedule, record_union_battle_victory_while_ep_held)


def constructed_hands(state, usa, csa, current="USA"):
    """Declare a card-timing fixture; not a shuffled/dealt game sample."""
    ids = usa + csa
    assert len(set(ids)) == len(ids)
    state.deck.hands = {"USA": usa[:], "CSA": csa[:]}
    state.deck.draw_pile = [n for n in range(1, 131) if n not in ids]
    state.deck.discard = []
    state.deck.removed = []
    state.deck.resolving = []
    state.phase = "strategy"
    state.current_side = current
    state.validate()


class SetupAndTurnContracts(unittest.TestCase):
    def test_section2_complete_piece_totals_and_command(self):
        s = new_1861_state(1)
        self.assertEqual(len(s.spaces), 244)
        self.assertEqual((s.total_infantry("USA"), s.total_infantry("CSA")), (19, 13))
        expected = {"Price": "Fayetteville, AR", "Polk": "Memphis", "A. Johnston": "Nashville",
                    "J. Johnston": "Winchester, VA", "Beauregard": "Manassas", "McDowell": "Washington, DC",
                    "Fremont": "St. Louis", "Butler": "Fort Monroe"}
        self.assertEqual({n: g["space"] for n, g in s.generals.items() if g["status"] == "map"}, expected)
        self.assertEqual(s.spaces["Washington, DC"].army, "Army of the Potomac")
        self.assertEqual(s.armies["Army of the Potomac"]["commander"], "McDowell")
        self.assertEqual(s.capitals, {"USA": "Washington, DC", "CSA": "Richmond"})
        self.assertEqual(s.sw, {"USA": {"value": 100, "direction": "-"}, "CSA": {"value": 100, "direction": "+"}})
        self.assertEqual((s.blockade, s.amphibious, s.emancipation, s.foreign_intervention), (0,0,False,False))

    def test_section2_control_and_actual_fort_counters(self):
        s = new_1861_state(1)
        for n in ["Harpers Ferry", "Fort Monroe", "Fort Pickens", "St. Louis"]:
            self.assertEqual(s.control_of(n), "USA")
        for n in ["Columbus, KY", "New Madrid", "Richmond", "Fort Sumter"]:
            self.assertEqual(s.control_of(n), "CSA")
        for n in ["Falmouth", "Wheeling", "Kansas City"]:
            self.assertIsNone(s.control_of(n))
        self.assertEqual({n for n, x in s.spaces.items() if x.fort == "CSA"}, {"Columbus, KY", "Dover, TN", "Richmond"})
        self.assertEqual({n for n, x in s.spaces.items() if x.fort == "USA"}, {"Washington, DC"})
        self.assertEqual(s.available_forts, {"USA":11,"CSA":3})
        self.assertEqual(sum(x.coastal_fort for x in s.spaces.values()), 8)
        self.assertEqual(s.state_control["Kentucky"], None)
        self.assertEqual(s.state_control["Virginia"], "CSA")

    def test_section3_2_actual_hand_schedule(self):
        self.assertEqual([hand_size(t) for t in range(1,14)], [4,5,6]+[7]*10)
        for bad in [0,14,True]:
            with self.assertRaises(ValueError): hand_size(bad)

    def test_section2_8_no_first_and_no_fall_infantry_reinforcements(self):
        self.assertEqual(reinforcement_schedule(1), ())
        self.assertEqual(reinforcement_schedule(2), ('reinforcement_A_USA','reinforcement_A_CSA',
            'reinforcement_B_USA','reinforcement_B_CSA','reinforcement_C_USA','reinforcement_C_CSA','general_reveal'))
        self.assertEqual(reinforcement_schedule(3), ('reinforcement_B_USA','reinforcement_B_CSA',
            'reinforcement_C_USA','reinforcement_C_CSA','general_reveal'))
        self.assertEqual(reinforcement_schedule(4)[0], 'reinforcement_A_USA')

    def test_actual130_card_deal_reproducible_and_without_extra_cards(self):
        s = new_1861_state(1)
        d = TurnDriver(s)
        cards = d.deal()
        self.assertEqual(cards, {"USA":[35,66,64,58],"CSA":[17,16,98,61]})
        self.assertEqual(len(s.deck.draw_pile), 122)
        self.assertEqual(s.phase, "initiative")
        s2 = new_1861_state(1)
        TurnDriver(s2).deal()
        self.assertEqual(s.canonical_hash(), s2.canonical_hash())
        with self.assertRaises(ValueError): d.deal()

    def test_json_resume_includes_future_rng_privately_and_exactly(self):
        s = new_1861_state(127)
        TurnDriver(s).deal()
        restored = WorldState.from_dict(json.loads(json.dumps(s.to_dict())))
        self.assertEqual(s.canonical_hash(), restored.canonical_hash())
        self.assertEqual(s.deck.draw_one("USA"), restored.deck.draw_one("USA"))
        self.assertEqual(s.canonical_hash(), restored.canonical_hash())

    def test_real_card_cannot_exist_in_two_zones(self):
        s = new_1861_state(1)
        s.deck.hands["USA"].append(s.deck.draw_pile[-1])
        with self.assertRaises(ValueError): s.validate()

    def test_empty_deck_reshuffles_only_available_cards(self):
        d = StrategyDeck.shuffled(1)
        # All130 remain assigned:124held,1resolving,1removed,4discard.
        d.draw_pile=[]
        d.hands={"USA":list(range(1,64)),"CSA":list(range(64,125))}
        d.resolving=[{"card":125,"side":"USA","use":"OC","kind":"normal"}]
        d.removed=[126]
        d.discard=[127,128,129,130]
        d.validate()
        self.assertIn(d.draw_one("USA"), {127,128,129,130})
        self.assertEqual(set(d.draw_pile) | {d.hands['USA'][-1]}, {127,128,129,130})
        self.assertNotIn(125,d.draw_pile)
        self.assertNotIn(126,d.draw_pile)
        self.assertEqual(d.shuffle_count,2)

    def test_confederate_initiative_commits_real_campaign(self):
        s=new_1861_state(2); constructed_hands(s,[12],[85,17]);s.phase='initiative'
        d=TurnDriver(s)
        with self.assertRaises(ValueError):d.choose_first('CSA',campaign_card=12)
        d.choose_first('CSA',campaign_card=85)
        with self.assertRaises(ValueError):d.play_normal('CSA',17,'DISCARD')
        with self.assertRaises(RulesBlocked):d.play_normal('CSA',85,'EC',authorization=CardAuthorization(event_legal=True))
        self.assertIn(85,s.hands['CSA'])
        self.assertEqual(s.normal_round,{'USA':0,'CSA':0})

    def test_stable_army_requires_real_sp_and_matching_location(self):
        s=new_1861_state(1)
        s.spaces['Washington, DC'].infantry['USA']=0
        with self.assertRaises(ValueError):s.validate()
        s=new_1861_state(1)
        s.armies['Army of the Potomac']['space']='Richmond'
        with self.assertRaises(ValueError):s.validate()
        s=new_1861_state(1)
        s.spaces['Washington, DC'].army=None
        with self.assertRaises(ValueError):s.validate()

    def test_army_space_can_hold_legal_excess_sp_above_fifteen(self):
        s=new_1861_state(1)
        s.spaces['Washington, DC'].infantry['USA']=16
        s.validate() #5.11/5.24:Army15 plusoneexcessSP is a legalstationaryposition.
        self.assertEqual(s.spaces['Washington, DC'].infantry['USA'],16)
        #This doesnotauthorizeanysingleArmyactivationtomoveall16.

    def test_real_cavalry_counts_as_sp_for_surviving_army(self):
        s=new_1861_state(1)
        s.generals['Pleasonton'].update(status='map',space='Washington, DC',revealed=True)
        s.spaces['Washington, DC'].generals.append('Pleasonton')
        s.spaces['Washington, DC'].infantry['USA']=0
        s.spaces['Washington, DC'].cavalry.append('Pleasonton')
        s.armies['Army of the Potomac']['cavalry'].append('Pleasonton')
        s.cavalry['Pleasonton']={'general':'Pleasonton','side':'USA','space':'Washington, DC','sp':1}
        s.validate() #One cavalrySP still preserves the actualArmy marker.
        s.cavalry['Pleasonton']['space']='Richmond'
        with self.assertRaises(ValueError):s.validate()

    def test_general_placement_cannot_silently_diverge_or_strand_a_man(self):
        s=new_1861_state(1)
        s.generals['Butler']['space']='Richmond'
        with self.assertRaises(ValueError):s.validate()
        s=new_1861_state(1)
        s.spaces['St. Louis'].infantry['USA']=0
        with self.assertRaises(ValueError):s.validate()
        s.spaces['St. Louis'].fort='USA';s.available_forts['USA']-=1
        s.validate() #A real fort supports the otherwiseinactivegeneral.

    def test_unadjudicated_campaign_zero_blocks_next_normal_card_centrally(self):
        s=new_1861_state(1,'campaign');constructed_hands(s,[12],[15]);s.sw['CSA']['value']=0
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked) as error:
            TurnDriver(s).play_normal('USA',12,'DISCARD')
        self.assertEqual(error.exception.subsystem,'victory_checkpoint')
        self.assertEqual(s.canonical_hash(),before)
        #TheguarddoesnotinventanearlyCampaignconditioninthe1861shortscenario.
        short=new_1861_state(1);constructed_hands(short,[12],[15]);short.sw['CSA']['value']=0
        TurnDriver(short).play_normal('USA',12,'DISCARD')
        self.assertFalse(short.game_over)

    def test_unknown_action_effect_is_atomic_blocker(self):
        s=new_1861_state(1);constructed_hands(s,[12],[15]);d=TurnDriver(s);before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):d.play_normal('USA',12,'OC')
        self.assertEqual(s.canonical_hash(),before)
        def unsupported(work):
            work.spaces['Washington, DC'].infantry['USA']+=100
            raise RulesBlocked('No actual event handler',subsystem='test')
        with self.assertRaises(RulesBlocked):d.play_normal('USA',12,'OC',unsupported)
        self.assertEqual(s.canonical_hash(),before)

    def test_normal_play_alternation_and_unequal_hand_finish(self):
        s=new_1861_state(1);constructed_hands(s,[12,15],[17]);d=TurnDriver(s)
        d.play_normal('USA',12,'DISCARD')
        self.assertEqual(s.current_side,'CSA')
        d.play_normal('CSA',17,'DISCARD')
        self.assertEqual(s.current_side,'USA')
        d.play_normal('USA',15,'DISCARD')
        self.assertEqual(s.normal_round,{'USA':2,'CSA':1})
        self.assertEqual(s.strategy_round,3)
        self.assertEqual(s.phase,'capital_relocation')
        self.assertIsNone(s.current_side)

    def test_objective_clock_counts_selection_normal_play_and_expires_before_third(self):
        s=new_1861_state(1);constructed_hands(s,[12,15,17],[])
        s.objectives['USA']={'target':'Falmouth','plays_remaining':2}
        d=TurnDriver(s)
        d.play_normal('USA',12,'DISCARD')
        self.assertEqual(s.objectives['USA'],{'target':'Falmouth','plays_remaining':1})
        d.play_normal('USA',15,'DISCARD')
        self.assertEqual(s.objectives['USA'],{'target':None,'plays_remaining':0})
        self.assertEqual(s.hands['USA'],[17]) #Expiredbeforeanactualthirdnormalplay.

    def test_response_does_not_advance_responding_side_objective(self):
        s=new_1861_state(1);constructed_hands(s,[35,15],[89,12])
        s.objectives['USA']={'target':'Falmouth','plays_remaining':2}
        s.objectives['CSA']={'target':'Lexington, KY','plays_remaining':2}
        def canceled_move(work):
            TurnDriver(work).play_response('CSA',89,
                lambda _:EffectReceipt('Quaker-counter-only-fixture',('3.32','4.25')),
                authorization=CardAuthorization(event_legal=True,response_window_legal=True))
            return EffectReceipt('canceled-outer-normal-clock-fixture',('3.32','4.25'))
        TurnDriver(s).play_normal('USA',35,'OC',canceled_move)
        self.assertEqual(s.objectives['USA']['plays_remaining'],1)
        self.assertEqual(s.objectives['CSA']['plays_remaining'],2)
        self.assertEqual(s.normal_round,{'USA':1,'CSA':0})

    def test_campaign_outer_counts_once_and_already_cleared_clock_stays_clear(self):
        s=new_1861_state(1);constructed_hands(s,[85,15],[])
        s.objectives['USA']={'target':'Falmouth','plays_remaining':2}
        def declared_submoves(work):
            #Counter-onlycertified-effectfixture,notanimplementedCampaignexecutor.
            for _ in range(2):
                self.assertEqual(work.objectives['USA']['plays_remaining'],2)
            return EffectReceipt('Campaign-outer-clock-fixture',('4.31',),details={'declared_submoves':2})
        TurnDriver(s).play_normal('USA',85,'EC',declared_submoves,
            authorization=CardAuthorization(event_legal=True))
        self.assertEqual(s.objectives['USA']['plays_remaining'],1)
        s.objectives['USA']={'target':None,'plays_remaining':0}
        TurnDriver(s).play_normal('USA',15,'DISCARD')
        self.assertEqual(s.objectives['USA'],{'target':None,'plays_remaining':0})

    def test_section3_32_paid_quaker_interrupt_retains_normal_round(self):
        s=new_1861_state(1);constructed_hands(s,[35,15],[89,12]);d=TurnDriver(s)
        def canceled_move(work):
            TurnDriver(work).play_response('CSA',89,
                lambda _:EffectReceipt('Quaker-cancels-move',('3.32','4.25'),details={'movement_canceled':True}),
                authorization=CardAuthorization(event_legal=True,response_window_legal=True))
            return EffectReceipt('paid-move-canceled',('3.32','4.25'))
        d.play_normal('USA',35,'OC',canceled_move)
        self.assertEqual(s.hands,{'USA':[15],'CSA':[12]})
        self.assertEqual(s.current_side,'CSA')
        self.assertEqual(s.normal_round,{'USA':1,'CSA':0})
        self.assertEqual(s.total_infantry('USA'),19)
        self.assertEqual(s.deck.discard,[89,35])

    def test_actual130_replacement_does_not_add_normal_play(self):
        s=new_1861_state(1);constructed_hands(s,[130,15],[12,17],current='CSA');d=TurnDriver(s)
        def battle_window(work):
            TurnDriver(work).play_response('USA',130,
                lambda _:EffectReceipt('actual-SiegeGuns-window',('4.25','#130'),details={'fort_drm_suppressed':True}),
                authorization=CardAuthorization(event_legal=True,response_window_legal=True,
                    remove_on_event=True,printed_replacement_draws=1))
            return EffectReceipt('battle-resolution-external',('4.25','#130'))
        d.play_normal('CSA',12,'OC',battle_window)
        self.assertIn(130,s.deck.removed)
        self.assertNotIn(130,s.deck.discard)
        self.assertEqual(len(s.hands['USA']),2) #spend1,printed replacement1.
        self.assertIn(15,s.hands['USA'])
        self.assertEqual(s.normal_round,{'USA':0,'CSA':1})
        self.assertEqual(s.current_side,'USA')
        self.assertEqual(s.total_infantry('USA'),19)

    def test_other_replacement_request_cannot_manufacture_a_draw(self):
        s=new_1861_state(1);constructed_hands(s,[130],[12],current='CSA');d=TurnDriver(s)
        before=s.canonical_hash()
        with self.assertRaises(ValueError):d.play_normal('CSA',12,'EC',authorization=CardAuthorization(event_legal=True,printed_replacement_draws=1))
        self.assertEqual(s.canonical_hash(),before)

    def test_special_last_card_oc_and_reshuffle_disposition(self):
        s=new_1861_state(1);constructed_hands(s,[81,12],[]);d=TurnDriver(s)
        s.objectives['USA']={'target':'Falmouth','plays_remaining':2}
        with self.assertRaises(ValueError):d.play_normal('USA',81,'OC')
        d.play_normal('USA',12,'DISCARD')
        self.assertEqual(s.objectives['USA']['plays_remaining'],1)
        def ep_as_oc(work):
            record_union_battle_victory_while_ep_held(work,total_prebattle_sp=6,winner='USA')
            return EffectReceipt('EP-last-OC',('4.41',))
        d.play_normal('USA',81,'OC',ep_as_oc)
        self.assertFalse(s.ep_qualified_while_held) #81alreadybeingusedasOC,nolatertrigger.
        self.assertFalse(s.emancipation)
        self.assertIn(81,s.deck.discard)
        self.assertNotIn(81,s.deck.removed)
        self.assertTrue(s.deck.reshuffle_before_next_turn)
        self.assertEqual(s.objectives['USA'],{'target':None,'plays_remaining':0}) #Forcedlastnormal81OCcounts.

    def test_ep_qualifies_only_actual_medium_large_victory_while_held(self):
        s=new_1861_state(1)
        record_union_battle_victory_while_ep_held(s,total_prebattle_sp=20,winner='USA')
        self.assertFalse(s.ep_qualified_while_held)
        constructed_hands(s,[81,12],[])
        record_union_battle_victory_while_ep_held(s,total_prebattle_sp=5,winner='USA')
        self.assertFalse(s.ep_qualified_while_held)
        record_union_battle_victory_while_ep_held(s,total_prebattle_sp=6,winner='CSA')
        self.assertFalse(s.ep_qualified_while_held)
        record_union_battle_victory_while_ep_held(s,total_prebattle_sp=6,winner='USA')
        self.assertTrue(s.ep_qualified_while_held)
        with self.assertRaises(ValueError):TurnDriver(s).play_normal('USA',12,'DISCARD')
        with self.assertRaises(RulesBlocked):TurnDriver(s).play_normal('USA',81,'EC',authorization=CardAuthorization(event_legal=True,remove_on_event=True))

    def test_fi_penultimate_exception_when_both_specials_held(self):
        s=new_1861_state(1);constructed_hands(s,[82,81],[]);d=TurnDriver(s)
        d.play_normal('USA',82,'OC',lambda _:EffectReceipt('FI-last-allowedOC',('4.42',)))
        self.assertEqual(s.hands['USA'],[81])
        self.assertTrue(s.deck.reshuffle_before_next_turn)
        self.assertFalse(s.foreign_intervention)
        s2=new_1861_state(1);constructed_hands(s2,[82],[]);s2.sw['CSA']['value']=110
        with self.assertRaises(ValueError):TurnDriver(s2).play_normal('USA',82,'OC')
        with self.assertRaises(RulesBlocked):TurnDriver(s2).play_normal('USA',82,'EC',authorization=CardAuthorization(event_legal=True,remove_on_event=True))

    def test_special_forced_discard_never_skips_event_condition(self):
        d=StrategyDeck.shuffled(1)
        #Deck fixtureusesphysicalidentitytransfer,nocardscreated.
        d.draw_pile.remove(82);d.hands['USA'].append(82)
        before=d.to_dict()
        with self.assertRaises(RulesBlocked):d.force_discard('USA',82)
        with self.assertRaises(RulesBlocked):d.force_discard('USA',82,special_qualified=True)
        self.assertEqual(d.to_dict(),before)
        d.force_discard('USA',82,special_qualified=False)
        self.assertIn(82,d.discard)
        self.assertTrue(d.reshuffle_before_next_turn)

    def test_union_red_river_oc_removal_and_unresolved_consequence_block(self):
        s=new_1861_state(1);constructed_hands(s,[14],[]);d=TurnDriver(s)
        with self.assertRaises(RulesBlocked):d.play_normal('USA',14,'OC')
        with self.assertRaises(ValueError):d.play_normal('USA',14,'DISCARD')
        #An externaladaptermustactuallyresolveprintedconsequence;receiptisbookkeepingfixtureonly.
        d.play_normal('USA',14,'OC',lambda _:EffectReceipt('RedRiver-consequence-certified',('#14','4.23')),
            authorization=CardAuthorization(red_river_consequence_resolved=True))
        self.assertIn(14,s.deck.removed)
        self.assertNotIn(14,s.deck.discard)
        s2=new_1861_state(1);constructed_hands(s2,[],[14],current='CSA')
        TurnDriver(s2).play_normal('CSA',14,'OC',lambda _:EffectReceipt('CSA14ordinaryOC',('4.22',)))
        self.assertIn(14,s2.deck.discard)
        self.assertNotIn(14,s2.deck.removed)

    def test_opponent_identities_and_future_randomness_absent_from_policy_view(self):
        s=new_1861_state(1);constructed_hands(s,[12],[81,130])
        a=s.public_view('USA')
        #Samecount,entirelydifferentconcealedopponenthandandfuturedraworder.
        s.deck.hands['CSA']=[15,17]
        s.deck.draw_pile=[n for n in range(1,131) if n not in [12,15,17]][::-1]
        s.validate()
        self.assertEqual(a,s.public_view('USA'))
        self.assertFalse(any(k in a for k in ['seed','deck','rng_state','dice_rng_state','general_rng_state','logs']))
        self.assertEqual(a['own_hand'],[12])
        self.assertEqual(a['opponent_card_count'],2)

    def test_blind_arrivals_hide_identity_in_spaces_armies_and_pools(self):
        s=new_1861_state(1);s.turn=2;s.phase='reinforcement_C_USA'
        s.generals['McDowell'].update(status='returning',space=None,revealed=True)
        s.spaces['Washington, DC'].generals.remove('McDowell')
        s.armies['Army of the Potomac']['commander']=None
        configure_general_pool(s,'USA','regular',['Buell','Burnside'],source_sections=('audited-fixture-cohort','10.61'))
        token=place_general_blind(s,'USA','regular','Washington, DC',has_loc=True,required_leaderless_destinations=('Washington, DC',))
        self.assertNotIn('general',token)
        a=s.public_view('USA')
        self.assertEqual(a['spaces']['Washington, DC']['generals'],[])
        self.assertEqual(a['spaces']['Washington, DC']['unrevealed_general_count'],1)
        self.assertIsNone(a['armies']['Army of the Potomac']['commander'])
        self.assertNotIn('Buell',json.dumps(a))
        self.assertNotIn('Burnside',json.dumps(a))
        self.assertEqual(a['general_pool_counts']['USA']['regular'],1)
        with self.assertRaises(ValueError):reveal_generals(s)

    def test_simultaneous_arrival_reveal_conserves_cavalry_sp_and_first_commander(self):
        s=new_1861_state(6);s.turn=2;s.phase='reinforcement_C_USA'
        s.generals['McDowell'].update(status='returning',space=None)
        s.spaces['Washington, DC'].generals.remove('McDowell')
        s.armies['Army of the Potomac']['commander']=None
        configure_general_pool(s,'USA','regular',['Buell','Burnside'],source_sections=('fixturecohort','10.61'))
        configure_general_pool(s,'USA','cavalry',['Pleasonton'],source_sections=('fixturecohort','10.61'))
        place_general_blind(s,'USA','regular','Washington, DC',has_loc=True,required_leaderless_destinations=('Washington, DC',))
        first=s.blind_arrivals[0]['general']
        place_general_blind(s,'USA','regular','Washington, DC',has_loc=True)
        place_general_blind(s,'USA','cavalry','Washington, DC',has_loc=True)
        self.assertEqual(s.spaces['Washington, DC'].infantry['USA'],5)
        self.assertFalse(s.cavalry)
        s.phase='general_reveal'
        reveal_generals(s)
        self.assertEqual(s.armies['Army of the Potomac']['commander'],first)
        self.assertEqual(s.spaces['Washington, DC'].infantry['USA'],4)
        self.assertEqual(len(s.spaces['Washington, DC'].cavalry),1)
        self.assertEqual(s.total_infantry('USA')+sum(x['sp'] for x in s.cavalry.values()),19)
        self.assertFalse(s.blind_arrivals)

    def test_bare_terminal_flag_or_false_result_is_atomic_rejection(self):
        s=new_1861_state(1);s.turn=3;s.phase='turn_end';d=TurnDriver(s)
        before=s.canonical_hash()
        def bare(work):
            work.game_over=True
            return EffectReceipt('bare-flag',('13.2',))
        d.register_phase('turn_end',bare)
        with self.assertRaises(ValueError):d.advance_phase()
        self.assertEqual(s.canonical_hash(),before)
        def false_winner(work):
            work.game_over=True
            work.result={'winner':'USA','rule':'13.2','checkpoint':'turn_end','reason':'Unjustified win'}
            return EffectReceipt('false-winner',('13.2',))
        d.register_phase('turn_end',false_winner)
        with self.assertRaises(ValueError):d.advance_phase()
        self.assertEqual(s.canonical_hash(),before)

    def test_source_1861_terminal_predicate_and_simultaneous_ambiguity(self):
        s=new_1861_state(1);s.turn=3;s.phase='turn_end';s.sw['CSA']['value']=79
        d=TurnDriver(s)
        def actual_win(work):
            work.game_over=True
            work.result={'winner':'USA','rule':'13.2','checkpoint':'turn_end','reason':'CSA SW79 is below80'}
            return EffectReceipt('actual-13.2-predicate',('13.2',))
        d.register_phase('turn_end',actual_win)
        d.advance_phase()
        self.assertTrue(s.game_over)
        self.assertEqual(s.phase,'game_over')
        self.assertEqual(s.result['winner'],'USA')
        #Aterminalpositionpredicateisnotafullprecedinggame.
        s2=new_1861_state(1);s2.turn=3;s2.phase='turn_end'
        s2.sw['CSA']['value']=79;s2.sw['USA']['value']=84
        s2.game_over=True;s2.result={'winner':'USA','rule':'13.2','checkpoint':'turn_end','reason':'Both SW conditions met'}
        with self.assertRaises(RulesBlocked):s2.validate()

    def test_known_campaign_terminal_checkpoint_and_no_further_cards(self):
        s=new_1861_state(1,'campaign');constructed_hands(s,[12],[15]);d=TurnDriver(s)
        def zero_csa(work):
            work.sw['CSA']['value']=0
            work.game_over=True
            work.result={'winner':'USA','rule':'17.21','checkpoint':'after_effect','reason':'Actual CSA SW reaches0'}
            return EffectReceipt('actual-17.21-predicate',('17.21',))
        d.play_normal('USA',12,'OC',zero_csa)
        self.assertEqual(s.phase,'game_over')
        self.assertIsNone(s.current_side)
        self.assertEqual(s.hands['CSA'],[15])
        before=s.canonical_hash()
        with self.assertRaises(ValueError):d.play_normal('CSA',15,'DISCARD')
        self.assertEqual(s.canonical_hash(),before)

    def test_unknown_terminal_rules_do_not_inherit_a_complete_game_claim(self):
        s=new_1861_state(1,'campaign');s.game_over=True
        s.result={'winner':'USA','rule':'17.99','checkpoint':'after_effect','reason':'No such rule'}
        with self.assertRaises(RulesBlocked):s.validate()
        # 17.22 is adjudicated: a claim with Confederate resources left is false.
        s.result={'winner':'USA','rule':'17.22','checkpoint':'after_effect','reason':'Resources remain'}
        with self.assertRaises(ValueError):s.validate()

    def test_noop_or_missing_required_phase_cannot_finish_a_game(self):
        s=new_1861_state(1);s.phase='political_pc';d=TurnDriver(s);before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):d.advance_phase()
        self.assertEqual(s.canonical_hash(),before)
        s.phase='turn_end';s.turn=3
        d.register_phase('turn_end',lambda _:EffectReceipt('not-a-victory-oracle',('13.2',)))
        with self.assertRaises(RulesBlocked):d.advance_phase()
        self.assertFalse(s.game_over)
        self.assertIsNone(s.result)


if __name__=='__main__':
    unittest.main(verbosity=2)
