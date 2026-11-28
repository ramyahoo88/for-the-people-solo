"""Independent decision fixtures; these are not full campaign tests."""
import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from policy import Candidate,PublicContext,DispatchDeck,choose,load_cards,load_dispatches


def context(hand,side='USA',**kw):
    return PublicContext(side=side,own_hand=tuple(hand),cards_left=len(hand),**kw)


def action(id='action',card=1,**kw):
    return Candidate(id=id,purpose='POLITICS',card_number=card,use='OC',target='Kentucky',legal=True,**kw)


class PolicyCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards=load_cards();cls.dispatches=load_dispatches()
        cls.dispatch=next(x for x in cls.dispatches if x['id']=='USA-01')

    def test_capital_rescue_precedes_dispatch_politics(self):
        political=action('state')
        rescue=replace(action('capital'),purpose='SECURE',target='Washington',urgency=2)
        result,_=choose(context([1]),self.dispatch,[political,rescue])
        self.assertEqual(result.id,'capital')

    def test_ep_first_opportunity_precedes_both_specials(self):
        ctx=context([81,82],mandatory_event_ids=(81,82),special_event_eligible=(81,82))
        ep=replace(action('ep',81),use='EC',event_legal=True,urgency=0)
        fi=replace(action('fi',82),use='EC',event_legal=True,urgency=0)
        for d in [self.dispatch,dict(self.dispatch,tie_direction='descending')]:
            result,info=choose(ctx,d,[fi,ep])
            self.assertEqual(result.id,'ep')
            self.assertIn('fi',info['rejected'])

    def test_mandatory_rules_override_policy_safety(self):
        ep=replace(action('ep',81),use='EC',event_legal=True,urgency=0,leaves_immediate_defeat=True)
        result,_=choose(context([81],special_event_eligible=(81,)),self.dispatch,[ep])
        self.assertEqual(result.id,'ep')

    def test_unqualified_ep_cannot_be_spent_early(self):
        result,info=choose(context([81,1]),self.dispatch,[action('early',81)])
        self.assertIsNone(result);self.assertIn('early',info['rejected'])

    def test_unqualified_ep_last_card_oc(self):
        result,_=choose(context([81]),self.dispatch,[action('late',81)])
        self.assertEqual(result.id,'late')

    def test_fi_penultimate_only_with_ep(self):
        result,_=choose(context([82,1]),self.dispatch,[action('fi',82)])
        self.assertIsNone(result)
        result,_=choose(context([82,81]),self.dispatch,[action('fi',82)])
        self.assertEqual(result.id,'fi')

    def test_qualified_fi_cannot_be_spent_as_oc(self):
        result,_=choose(context([82],special_event_eligible=(82,)),self.dispatch,[action('fi',82)])
        self.assertIsNone(result)

    def test_enemy_event_is_not_triggered_by_oc(self):
        enemy=replace(action('enemy',15),use='EC',event_legal=True)
        oc=action('ops',15)
        result,info=choose(context([15]),self.dispatch,[enemy,oc])
        self.assertEqual(result.id,'ops');self.assertIn('enemy',info['rejected'])

    def test_real_hand_must_pay(self):
        result,_=choose(context([1]),self.dispatch,[action('unheld',15)])
        self.assertIsNone(result)

    def test_three_strategy_general_not_activated_by_one_oc(self):
        result,_=choose(context([1]),self.dispatch,[action('cost',1,minimum_ops=3)])
        self.assertIsNone(result)

    def test_lowest_adequate_ops_precedes_retention(self):
        # #1 is a1-OC Union event; #16 is a3-OC Confederate event.
        c1=action('one',1,event_usefulness=2)
        three=next(c['number'] for c in self.cards.values() if c['ops']==3 and c['event_side']=='CSA')
        c3=action('three',three)
        result,_=choose(context([1,three]),self.dispatch,[c3,c1])
        self.assertEqual(result.id,'one')

    def test_same_oc_enemy_event_precedes_useless_own_event(self):
        result,_=choose(context([1,15]),self.dispatch,[action('own',1),action('enemy',15)])
        self.assertEqual(result.id,'enemy')

    def test_red_river_is_real_oc_with_consequences(self):
        ec=replace(action('rr_event',14),use='EC',event_legal=True)
        discard=replace(action('rr_discard',14),use='DISCARD')
        oc=action('rr_oc',14)
        result,info=choose(context([14]),self.dispatch,[ec,discard,oc])
        self.assertEqual(result.id,'rr_oc');self.assertEqual(len(info['rejected']),2)

    def test_campaign_cannot_reuse_an_sp(self):
        c=replace(action('campaign',83),purpose='CAMPAIGN',use='EC',event_legal=True,
                  campaign_moves=(('army-A','sp1'),('army-B','sp1')))
        result,_=choose(context([83]),self.dispatch,[c]);self.assertIsNone(result)

    def test_campaign_has_one_naval_activation(self):
        c=replace(action('campaign',83),purpose='CAMPAIGN',use='EC',event_legal=True,
                  campaign_moves=(('sp1',),('sp2',)),naval_activations=2)
        result,_=choose(context([83]),self.dispatch,[c]);self.assertIsNone(result)

    def test_minor_campaign_cannot_activate_three_forces(self):
        c=replace(action('campaign',85),purpose='CAMPAIGN',use='EC',event_legal=True,
                  campaign_moves=(('sp1',),('sp2',),('sp3',)))
        result,_=choose(context([85]),self.dispatch,[c]);self.assertIsNone(result)

    def test_event_activation_is_not_limited_by_oc_value(self):
        # A real Campaign event activates per its event, irrespective of an
        # ordinary commander's OC cost. Event legality still externally checked.
        c=replace(action('campaign',85,minimum_ops=3),purpose='CAMPAIGN',use='EC',event_legal=True,
                  campaign_moves=(('sp1',),('sp2',)))
        result,_=choose(context([85]),self.dispatch,[c]);self.assertEqual(result.id,'campaign')

    def test_unfavorable_attack_is_not_forced_by_dispatch(self):
        attack=replace(action('bad'),purpose='ATTACK',favorable_pairs=6,prospect_outcome='capture_and_survive')
        result,_=choose(context([1]),self.dispatch,[attack]);self.assertIsNone(result)

    def test_compulsory_attack_ignores_voluntary_threshold(self):
        attack=replace(action('forced'),purpose='ATTACK',favorable_pairs=6,prospect_outcome='capture_and_survive',attack_is_forced=True,leaves_immediate_defeat=True)
        result,_=choose(context([1]),self.dispatch,[attack]);self.assertEqual(result.id,'forced')

    def test_certified_immediate_victory_is_not_a_die_dependent_guess(self):
        false_win=replace(action('guess'),urgency=1,future_victory_certain=False)
        result,_=choose(context([1]),self.dispatch,[false_win]);self.assertIsNone(result)

    def test_hopeless_position_does_not_create_free_pass(self):
        c=replace(action('lastchance'),leaves_immediate_defeat=True)
        result,info=choose(context([1]),self.dispatch,[c])
        self.assertEqual(result.id,'lastchance');self.assertTrue(info['unavoidable_exposure_fallback'])

    def test_no_opponent_hand_parameter(self):
        with self.assertRaises(TypeError):
            PublicContext(side='USA',own_hand=(1,),cards_left=1,opponent_hand=(83,))

    def test_voluntary_attack_cannot_omit_forecast(self):
        result,_=choose(context([1]),self.dispatch,[replace(action('unchecked'),purpose='ATTACK')])
        self.assertIsNone(result)

    def test_raw_battle_wins_are_not_territorial_forecast(self):
        c=replace(action('wrongmetric'),purpose='ATTACK',favorable_pairs=36,prospect_outcome='raw_battle_wins')
        result,_=choose(context([1]),self.dispatch,[c]);self.assertIsNone(result)

    def test_empty_campaign_does_not_pass_as_useful_play(self):
        c=replace(action('empty',83),purpose='CAMPAIGN',use='EC',event_legal=True)
        result,_=choose(context([83]),self.dispatch,[c]);self.assertIsNone(result)

    def test_active_two_play_objective_precedes_fresh_ordinary_purpose(self):
        politics=action('new')
        continuation=replace(action('continue'),purpose='MANEUVER',target='Nashville')
        result,_=choose(context([1],objective='Nashville',objective_plays_remaining=1),self.dispatch,[politics,continuation])
        self.assertEqual(result.id,'continue')

    def test_large_opponent_hand_prevents_false_phase_end_urgency(self):
        ordinary=replace(action('ordinary'),purpose='POLITICS',target='Useful')
        premature=replace(action('premature'),purpose='RAID',target='Exposed',urgency=4)
        result,_=choose(context([1],opponent_cards_left=5),self.dispatch,[ordinary,premature])
        self.assertEqual(result.id,'ordinary')

    def test_compulsory_move_bypasses_voluntary_usefulness(self):
        c=replace(action('compulsory'),purpose='ATTACK',meaningful=False,attack_is_forced=True,leaves_immediate_defeat=True)
        result,_=choose(context([1]),self.dispatch,[c]);self.assertEqual(result.id,'compulsory')

    def test_mandatory_event_ignores_optional_forecast_veto(self):
        c=replace(action('ep',81),use='EC',event_legal=True,urgency=0,favorable_pairs=0,meaningful=False)
        result,_=choose(context([81],special_event_eligible=(81,)),self.dispatch,[c]);self.assertEqual(result.id,'ep')

    def test_uncertain_forecast_cannot_claim_certified_win(self):
        c=replace(action('maybe'),urgency=1,future_victory_certain=True,favorable_pairs=12,prospect_outcome='verified_objective')
        result,_=choose(context([1]),self.dispatch,[c]);self.assertIsNone(result)

    def test_campaign_empty_force_is_not_an_activation(self):
        c=replace(action('emptyforce',83),purpose='CAMPAIGN',use='EC',event_legal=True,campaign_moves=((),))
        result,_=choose(context([83]),self.dispatch,[c]);self.assertIsNone(result)

    def test_special_army_naval_metadata_must_be_naval(self):
        c=replace(action('fakenaval',83),purpose='CAMPAIGN',use='EC',event_legal=True,
                  campaign_moves=(('Army-TN','infantry1'),),special_army_naval=True,naval_activations=0)
        result,_=choose(context([83]),self.dispatch,[c]);self.assertIsNone(result)

    def test_emergency_takes_best_legal_chance_even_below_ordinary_gate(self):
        low=replace(action('low'),purpose='ATTACK',urgency=2,favorable_pairs=2,prospect_outcome='verified_objective')
        better=replace(low,id='better',favorable_pairs=8)
        fallback=replace(action('discard'),use='DISCARD')
        result,_=choose(context([1]),self.dispatch,[fallback,low,better]);self.assertEqual(result.id,'better')


class DeckCases(unittest.TestCase):
    def test_live_objective_cannot_promote_discard_over_useful_play(self):
        for d in load_dispatches():
            card=1 if d['side']=='USA' else 15
            ctx=context([card],side=d['side'],objective='Nashville',objective_plays_remaining=1)
            useful=Candidate('useful','POLITICS',card,'OC','Grafton',legal=True)
            discard=Candidate('discard','POLITICS',card,'DISCARD','Nashville',legal=True,meaningful=False)
            result,_=choose(ctx,d,[discard,useful])
            self.assertEqual(result.id,'useful',d['id'])

    def test_no_card_duplicated_or_lost_before_reshuffle(self):
        for side in ['USA','CSA']:
            d=DispatchDeck(side,501)
            first=[d.reveal() for _ in range(24)]
            second=[d.reveal() for _ in range(24)]
            self.assertEqual(len(set(first)),24)
            self.assertEqual(set(first),set(second))
            self.assertEqual(d.reshuffles,1)

    def test_restore_exactly_at_exhaustion(self):
        d=DispatchDeck('USA',917)
        for _ in range(24):d.reveal()
        restored=DispatchDeck.restore(json.loads(json.dumps(d.snapshot())))
        self.assertEqual(restored.draw_pile,[])
        self.assertEqual(len(restored.discard)+1,24)
        self.assertEqual([d.reveal() for _ in range(60)],[restored.reveal() for _ in range(60)])

    def test_fresh_seeds_reproduce_and_differ(self):
        def sequence(seed):
            d=DispatchDeck('CSA',seed);return [d.reveal() for _ in range(48)]
        self.assertEqual(sequence(514),sequence(514))
        self.assertNotEqual(sequence(514),sequence(515))

    def test_every_faction_has_proactive_command_and_political_routes(self):
        for side in ['USA','CSA']:
            purposes={p for c in load_dispatches() if c['side']==side for p in c['purposes']}
            self.assertTrue({'COMMAND','POLITICS','MANEUVER','SUPPORT','ATTACK'}<=purposes)


if __name__=='__main__':unittest.main(verbosity=2)
