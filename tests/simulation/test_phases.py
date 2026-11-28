"""Source-grounded phase positions; no complete-game or map-oracle claim."""
import unittest
from src.simulation.state import new_1861_state, RulesBlocked
from src.simulation.turns import TurnDriver
from src.simulation.phases import (resolve_political_pc, resolve_attrition, resolve_weariness,
    resolve_capital_presence_only, register_phase_components)


def move_infantry(s, side, origin, target, n):
    """Construct a legal-position fixture, not assert the unmodeled move route."""
    s.spaces[origin].infantry[side]-=n;s.spaces[target].infantry[side]+=n


def add_cavalry(s, name, side, space, infantry_origin):
    s.spaces[infantry_origin].infantry[side]-=1
    s.spaces[space].cavalry.append(name);s.spaces[space].generals.append(name)
    s.generals[name].update(status='map',space=space,revealed=True)
    s.cavalry[name]={'general':name,'side':side,'space':space,'sp':1}


class PhaseContracts(unittest.TestCase):
    def test_initial_occupation_has_no_new_conversions_or_sw(self):
        s=new_1861_state(1);s.phase='political_pc';old=s.sw.copy()
        def no_needed_supply(*_):raise AssertionError('No changed control needs a LOC query')
        receipt=resolve_political_pc(s,no_needed_supply)
        self.assertEqual(receipt.details['conversions'],[])
        self.assertEqual(s.sw,old)
        self.assertEqual((s.total_infantry('USA'),s.total_infantry('CSA')),(19,13))

    def test_dynamic_chain_rechecks_loc_after_each_conversion(self):
        s=new_1861_state(1);s.phase='political_pc'
        move_infantry(s,'USA','Pittsburgh','Falmouth',1)
        move_infantry(s,'USA','Pittsburgh','Lexington, KY',1)
        move_infantry(s,'USA','Columbus, OH','Frankfort',1)
        #Declaredrealconnection/LOCwitness; thiscallbackisnotafullmapresolver.
        def loc(work,side,name):
            self.assertEqual(side,'USA')
            return {'Falmouth':True,'Lexington, KY':work.control_of('Falmouth')=='USA',
                    'Frankfort':work.control_of('Lexington, KY')=='USA'}[name]
        receipt=resolve_political_pc(s,loc)
        self.assertEqual([x['space'] for x in receipt.details['conversions']],['Falmouth','Lexington, KY','Frankfort'])
        self.assertTrue(all(s.control_of(n)=='USA' for n in ['Falmouth','Lexington, KY','Frankfort']))
        self.assertEqual(s.sw['USA']['value'],100)

    def test_unknown_loc_rolls_back_even_other_certain_conversions(self):
        s=new_1861_state(1);s.phase='political_pc'
        move_infantry(s,'USA','Pittsburgh','Falmouth',1)
        move_infantry(s,'USA','Pittsburgh','Frankfort',1)
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_political_pc(s,lambda work,side,n:True if n=='Falmouth' else None)
        self.assertEqual(s.canonical_hash(),before)

    def test_certified_oos_infantry_does_not_flip_pc(self):
        s=new_1861_state(1);s.phase='political_pc'
        move_infantry(s,'USA','Columbus, OH','Falmouth',1)
        resolve_political_pc(s,lambda *_:False)
        self.assertIsNone(s.spaces['Falmouth'].pc)

    def test_source_nashville_resource_destroys_once_with_real_fortunes(self):
        s=new_1861_state(1);s.phase='political_pc'
        #Declarepost-battleoccupationwithoutreplayingtheearlierbattle.
        move_infantry(s,'CSA','Nashville','Richmond',1)
        s.spaces['Nashville'].generals.remove('A. Johnston')
        s.spaces['Richmond'].generals.append('A. Johnston');s.generals['A. Johnston']['space']='Richmond'
        move_infantry(s,'USA','Columbus, OH','Nashville',1)
        self.assertEqual(s.spaces['Nashville'].resource_value,5)
        receipt=resolve_political_pc(s,lambda *_:True)
        self.assertEqual(s.sw,{'USA':{'value':107,'direction':'+'},'CSA':{'value':92,'direction':'-'}})
        self.assertTrue(s.spaces['Nashville'].resource_destroyed)
        self.assertEqual(receipt.details['resources_destroyed'],[{'space':'Nashville','value':5}])
        resolve_political_pc(s,lambda *_:True)
        self.assertEqual(s.sw['USA']['value'],107)

    def test_known_resource_value_cannot_be_silently_overridden_to_zero(self):
        s=new_1861_state(1);s.phase='political_pc'
        move_infantry(s,'CSA','Nashville','Richmond',1)
        s.spaces['Nashville'].generals.remove('A. Johnston')
        s.spaces['Richmond'].generals.append('A. Johnston');s.generals['A. Johnston']['space']='Richmond'
        move_infantry(s,'USA','Columbus, OH','Nashville',1)
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_political_pc(s,lambda *_:True,resource_values=lambda work,name:0)
        self.assertEqual(s.canonical_hash(),before)

    def test_unknown_resource_identity_is_not_assumed_zero(self):
        s=new_1861_state(1);s.phase='political_pc'
        move_infantry(s,'USA','Columbus, OH','Wilmington, NC',1)
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_political_pc(s,lambda *_:True)
        self.assertEqual(s.canonical_hash(),before)
        #An independentlycertifiednon-resourcepredicatepermitsonlythatknownzero.
        resolve_political_pc(s,lambda *_:True,resource_values=lambda work,name:0)
        self.assertEqual(s.control_of('Wilmington, NC'),'USA')
        self.assertEqual(s.control_of('Fort Fisher'),'USA')
        self.assertEqual(s.sw['USA']['value'],103)

    def test_coastal_landing_requires_later_loc_conversion_and_fort_sw(self):
        s=new_1861_state(1);s.phase='political_pc'
        move_infantry(s,'USA','Fort Monroe','Fort Fisher',1)
        self.assertEqual(s.control_of('Fort Fisher'),'CSA')
        resolve_political_pc(s,lambda *_:False)
        self.assertEqual(s.control_of('Fort Fisher'),'CSA') #8.3immunityisnotLOC.
        receipt=resolve_political_pc(s,lambda *_:True)
        self.assertEqual(s.control_of('Fort Fisher'),'USA')
        self.assertEqual(s.sw,{'USA':{'value':103,'direction':'+'},'CSA':{'value':96,'direction':'-'}})
        self.assertEqual(receipt.details['coastal_captures'],['Fort Fisher'])

    def test_port_conversion_flips_only_ungarrisoned_associated_fort(self):
        for garrisoned in [False,True]:
            with self.subTest(garrisoned=garrisoned):
                s=new_1861_state(1);s.phase='political_pc'
                move_infantry(s,'USA','Columbus, OH','Charleston, SC',1)
                if not garrisoned:move_infantry(s,'CSA','Fort Sumter','Richmond',1)
                resolve_political_pc(s,lambda *_:True)
                self.assertEqual(s.control_of('Charleston, SC'),'USA')
                self.assertEqual(s.control_of('Fort Sumter'),'CSA' if garrisoned else 'USA')
                self.assertEqual(s.sw['USA']['value'],105 if garrisoned else 106)

    def test_native_recovery_does_not_repair_or_redestroy_resource(self):
        s=new_1861_state(1);s.phase='political_pc'
        s.spaces['Nashville'].pc='USA';s.spaces['Nashville'].resource_destroyed=True
        s.destroyed_resources=['Nashville']
        resolve_political_pc(s,lambda *_:True)
        self.assertIsNone(s.spaces['Nashville'].pc)
        self.assertTrue(s.spaces['Nashville'].resource_destroyed)
        self.assertEqual(s.sw['CSA']['value'],100)

    def test_cavalry_removes_enemy_border_pc_never_places_new_pc(self):
        for prior in [None,'USA']:
            with self.subTest(prior=prior):
                s=new_1861_state(1);s.phase='political_pc'
                add_cavalry(s,'Stuart','CSA','Wheeling','Manassas');s.spaces['Wheeling'].pc=prior
                receipt=resolve_political_pc(s,lambda *_:None)
                self.assertIsNone(s.spaces['Wheeling'].pc)
                self.assertEqual(s.sw['CSA']['value'],100)
                self.assertEqual(len(receipt.details['cavalry_pc_removals']),0 if prior is None else 1)

    def test_cavalry_removal_opens_infantry_loc_before_phase_ends(self):
        for blocked_result in [False,None]:
            with self.subTest(blocked_result=blocked_result):
                s=new_1861_state(1);s.phase='political_pc'
                add_cavalry(s,'Pleasonton','USA','Falmouth','Pittsburgh')
                move_infantry(s,'USA','Pittsburgh','Lexington, KY',1)
                s.spaces['Falmouth'].pc='CSA';s.spaces['Lexington, KY'].pc='CSA'
                def loc(work,side,name):
                    self.assertEqual(name,'Lexington, KY')
                    return True if work.control_of('Falmouth') in {None,'USA'} else blocked_result
                receipt=resolve_political_pc(s,loc)
                self.assertIsNone(s.spaces['Falmouth'].pc) #CavalrydoesnotplaceUnionPC.
                self.assertEqual(s.spaces['Lexington, KY'].pc,'USA')
                self.assertEqual(receipt.details['cavalry_pc_removals'],[{'space':'Falmouth','side':'USA'}])
                self.assertEqual(receipt.details['conversions'],[{'space':'Lexington, KY','side':'USA'}])

    def test_campaign_pc_zero_stops_at_actual_step_before_following_phases(self):
        s=new_1861_state(1,'campaign');s.phase='political_pc';s.sw['CSA']={'value':1,'direction':'-'}
        move_infantry(s,'USA','Fort Monroe','Fort Fisher',1)
        d=TurnDriver(s);register_phase_components(d,lambda *_:True)
        d.advance_phase()
        self.assertTrue(s.game_over);self.assertEqual(s.phase,'game_over')
        self.assertEqual(s.result['rule'],'17.21')
        self.assertEqual(s.result['checkpoint'],'political_pc')

    def test_required_state_control_step_is_still_a_blocker(self):
        s=new_1861_state(1);s.phase='political_pc';d=TurnDriver(s)
        register_phase_components(d,lambda *_:True)
        d.advance_phase();self.assertEqual(s.phase,'political_state')
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):d.advance_phase()
        self.assertEqual(s.canonical_hash(),before)

    def test_capital_replacement_is_not_voluntary_or_automatic(self):
        s=new_1861_state(1);s.phase='capital_relocation'
        resolve_capital_presence_only(s)
        s.capitals['USA']=None;before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_capital_presence_only(s)
        self.assertEqual(s.canonical_hash(),before)

    def test_fall_weariness_and_ep_guilt_use_real_direction(self):
        for turn in [2,3,12,13]:
            for ep in [False,True]:
                with self.subTest(turn=turn,ep=ep):
                    s=new_1861_state(1,'campaign');s.phase='political_weariness';s.turn=turn;s.emancipation=ep
                    resolve_weariness(s)
                    self.assertEqual(s.sw['USA']['value'],95 if turn%3==0 else 100)
                    self.assertEqual(s.sw['CSA']['value'],92 if turn%3==0 and ep else 100)

    def test_campaign_weariness_zero_does_not_continue_into_attrition(self):
        s=new_1861_state(1,'campaign');s.phase='political_weariness';s.turn=3;s.emancipation=True
        s.sw['CSA']={'value':5,'direction':'-'}
        d=TurnDriver(s);register_phase_components(d,lambda *_:True);d.advance_phase()
        self.assertTrue(s.game_over);self.assertEqual(s.phase,'game_over')
        self.assertEqual(s.result['checkpoint'],'political_weariness')

    def test_official_attrition_examples_use_new_size_for_forage(self):
        for initial,expected in [(3,2),(7,4)]:
            with self.subTest(initial=initial):
                s=new_1861_state(1);s.phase='attrition'
                #PreserveactualtotalSPwhileconstructingthepublishedsizewitness.
                extra=initial-1
                take=min(extra,4);move_infantry(s,'USA','Washington, DC','Cincinnati',take);extra-=take
                if extra:move_infantry(s,'USA','Pittsburgh','Cincinnati',extra)
                receipt=resolve_attrition(s,lambda work,side,n:n!='Cincinnati')
                self.assertEqual(s.spaces['Cincinnati'].infantry['USA'],expected)
                row=next(x for x in receipt.details['losses'] if x['space']=='Cincinnati')
                self.assertEqual(row['forage_loss'],0 if initial==3 else 1)

    def test_coastal_forage_ambiguity_blocks_only_when_material(self):
        s=new_1861_state(1);s.phase='attrition'
        move_infantry(s,'USA','Pittsburgh','Fort Monroe',2)
        move_infantry(s,'USA','Columbus, OH','Fort Monroe',1)
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_attrition(s,lambda work,side,n:n!='Fort Monroe')
        self.assertEqual(s.canonical_hash(),before)
        for exempt,expected in [(True,3),(False,2)]:
            clone=s.clone()
            resolve_attrition(clone,lambda work,side,n:n!='Fort Monroe',coastal_forage_exempt=exempt)
            self.assertEqual(clone.spaces['Fort Monroe'].infantry['USA'],expected)
        clone=s.clone();clone.spaces['Fort Monroe'].infantry['USA']=3
        resolve_attrition(clone,lambda work,side,n:n!='Fort Monroe')
        self.assertEqual(clone.spaces['Fort Monroe'].infantry['USA'],2)

    def test_unknown_loc_does_not_block_source_three_to_two_outcome(self):
        s=new_1861_state(1);s.phase='attrition'
        move_infantry(s,'USA','Washington, DC','Pittsburgh',2)
        def loc(work,side,name):
            if name=='Washington, DC':raise AssertionError('3->2doesnotneedaLOCcertificate')
            return True
        receipt=resolve_attrition(s,loc)
        self.assertEqual(s.spaces['Washington, DC'].infantry['USA'],2)
        row=next(x for x in receipt.details['losses'] if x['space']=='Washington, DC')
        self.assertIn('not_queried',row['supply_evaluation'])
        self.assertEqual(row['forage_loss'],0)

    def test_unknown_material_supply_is_atomic_even_after_earlier_losses(self):
        s=new_1861_state(1);s.phase='attrition'
        move_infantry(s,'USA','Pittsburgh','Cincinnati',2)
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_attrition(s,lambda work,side,n:None if n=='Washington, DC' else True)
        self.assertEqual(s.canonical_hash(),before)

    def test_cavalry_casualty_choice_is_not_silently_assumed(self):
        s=new_1861_state(1);s.phase='attrition'
        move_infantry(s,'USA','Pittsburgh','Cincinnati',1)
        add_cavalry(s,'Pleasonton','USA','Cincinnati','Pittsburgh')
        before=s.canonical_hash()
        with self.assertRaises(RulesBlocked):resolve_attrition(s,lambda *_:True)
        self.assertEqual(s.canonical_hash(),before)

    def test_low_strength_unknown_supply_cannot_create_a_loss(self):
        s=new_1861_state(1);s.phase='attrition'
        #Washington5issupplied;everyotherstackhas<=3andknownnormalfloor.
        receipt=resolve_attrition(s,lambda work,side,n:True)
        self.assertEqual(s.total_infantry('USA'),18)
        self.assertEqual(s.total_infantry('CSA'),12)
        self.assertEqual(s.spaces['Fort Monroe'].infantry['USA'],1)
        self.assertFalse(any(x['space']=='Fort Monroe' for x in receipt.details['supply_checks']))


if __name__=='__main__':unittest.main(verbosity=2)
