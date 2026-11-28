"""One strict Spring1861 plumbing smoke; NOT bot policy or a complete game."""
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

from src.simulation.state import new_1861_state,RulesBlocked
from src.simulation.turns import TurnDriver,EffectReceipt,CAMPAIGNS
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver
from src.simulation.phases import register_phase_components
from src.simulation.state_control import register_state_control
from src.simulation.event_adapter import play_normal_event
from src.simulation.victory import campaign_checkpoint

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(os.environ.get('FTP_VERIFY_OUTPUT',ROOT/'tmp/component-checks'))


def run_kernel_spring_smoke():
    """Actual cards/phases with predeclared legal human choices, no paper bot."""
    state=new_1861_state(1,'1861')
    initial=state.to_dict();graph=MapGraph.load()
    driver=TurnDriver(state)
    hands=driver.deal()
    if any(n in {14,81,82} for h in hands.values() for n in h):
        raise AssertionError('Fixture requires ordinary hands; never discard a forbidden card')
    if any(n in CAMPAIGNS for n in hands['CSA']):
        raise AssertionError('No Campaigninitiativeassessmentisdeclaredinthisfixedfixture')
    driver.choose_first('USA')
    #Predeclaredhuman-scriptchoicesonly. Discardingordinarycardispermitted4.23.
    #64isexecutedbytheactualnormal-eventadapter,nota fabricatedEffectReceipt.
    script=[('USA',35,'DISCARD'),('CSA',17,'DISCARD'),('USA',66,'DISCARD'),('CSA',16,'DISCARD'),
            ('USA',64,'EC'),('CSA',98,'DISCARD'),('USA',58,'DISCARD'),('CSA',61,'DISCARD')]
    plays=[]
    for side,number,use in script:
        before={'side_to_act':state.current_side,'own_hand':state.hands[side][:],
                'opponent_count':len(state.hands['CSA' if side=='USA' else'USA']),
                'SW':json.loads(json.dumps(state.sw))}
        if use=='EC':receipt=play_normal_event(driver,side,number)
        else:receipt=driver.play_normal(side,number,'DISCARD')
        plays.append({'side':side,'card':number,'use':use,'before':before,
            'receipt':asdict(receipt),'after_side_to_act':state.current_side,'afterSW':json.loads(json.dumps(state.sw))})
    #Use actual live supply witnesses. No all-in-supply mask or forced negative.
    def loc(work,side,name):return SupplyResolver(work,graph).loc(side,name)
    register_phase_components(driver,loc)
    register_state_control(driver)
    #Strict actualturn1endingadjudication; allotherturnsremainunsupportedhere.
    def finish_spring(work):
        if work.scenario!='1861' or work.turn!=1 or work.phase!='turn_end':
            raise RulesBlocked('This smoke implements only actualSpring1861 end-turn',subsystem='turn_end')
        #13.2cannotendscenarioatt1; all17.21/17.22automaticconditionsalsoactuallyfalse.
        known_resource=next((n for n,s in work.spaces.items() if s.resource_value and not s.resource_destroyed),None)
        if known_resource is None:
            raise RulesBlocked('Resourceendingunknown',subsystem='victory')
        score=campaign_checkpoint(work.sw['USA']['value'],work.sw['CSA']['value'],turn=1,
                                  checkpoint='turn_end',all_resources_destroyed=False)
        if score.winner is not None:
            raise RulesBlocked('Unexpectedactualendingrequiresfulladjudication',subsystem='victory')
        return EffectReceipt('actual-Spring1861-continues',('3.6','13.2','17.21-17.22'),details={
            'scenario_final_turn':3,'current_turn':1,'actual_no_automatic_win':score.to_dict(),
            'known_undestroyed_resource':known_resource})
    driver.register_phase('turn_end',finish_spring)
    phases=[]
    while state.turn==1:
        phase=state.phase
        receipt=driver.advance_phase()
        phases.append({'phase':phase,'receipt':asdict(receipt),'after_phase':state.phase,'after_turn':state.turn})
    before_block=state.canonical_hash()
    try:
        driver.advance_phase()
    except RulesBlocked as error:
        next_block=error.to_dict()
    else:
        raise AssertionError('Unimplementedmandatoryturn2reinforcementmustnotbeignored')
    if state.canonical_hash()!=before_block:
        raise AssertionError('Unknownnextphasechangedtheactualstate')
    paths=['src/simulation/state.py','src/simulation/turns.py','src/simulation/graph.py',
        'src/simulation/supply.py','src/simulation/phases.py','src/simulation/state_control.py',
        'src/simulation/event_adapter.py','src/simulation/events.py','src/simulation/victory.py',
        'data/rules_profile.json','data/module_cards.json','data/module_spaces.json',
        'data/simulation/map_east.json','data/simulation/map_center.json','data/simulation/map_west.json',
        'tests/simulation/test_turn_integration.py']
    receipt={'scope':'One complete Spring1861 game-kernel turn with predeclared human-script choices; not A House Divided policy, a purposeful opponent, a whole scenario, a full game or a strength sample',
        'seed':{'strategy_python':1,'strategy_deal':'alternatingUSA-first actual4cards each',
                'note':'NoJavaScripthelperseed equivalence; noDispatchdecksusedbecausebothrolesarehuman-scriptfixtures'},
        'initial_hands_private_for_reproduction':hands,'initial_state_hash':sha256(json.dumps(initial,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
        'normal_plays':plays,'phase_sequence':phases,'next_required_blocker':next_block,
        'final':{'turn':state.turn,'phase':state.phase,'normal_round':state.normal_round,'strategy_round':state.strategy_round,
            'infantry_totals':{side:state.total_infantry(side) for side in ['USA','CSA']},
            'infantry_positions':{side:{n:s.infantry[side] for n,s in state.spaces.items() if s.infantry[side]} for side in ['USA','CSA']},
            'SW':state.sw,'state_control':state.state_control,'border_first_control':state.border_first_control,
            'hands':state.hands,'draw_cards':len(state.deck.draw_pile),'discard':state.deck.discard,'removed':state.deck.removed,
            'strategy_draws':state.deck.draws,'strategy_shuffle_count':state.deck.shuffle_count,
            'game_over':state.game_over,'result':state.result},
        'completed_kernel_turns':1,'completed_bot_turns':0,'complete_games':0,'complete_campaigns':0,
        'source_sha256':{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},
        'limits':['Human script only: legal ordinary discards are deliberately noncompetitive; this does not execute the paper bot policy',
            'One fixed seed and one no-battle/no-interrupt branch; no independent game-strength sample',
            'A real positive Washington LOC witness is required for material attrition; three-SP forces lose one regardless of forage, with no invented supply certificate',
            'Most normal actions, events, responses and reinforcements remain unsupported; the first required next phase blocks',
            'Full current physical map/card parity remains a declared source-profile limit']}
    return receipt,state


class StrictKernelTurnSmoke(unittest.TestCase):
    def test_actual_seed_one_full_spring_kernel_turn_then_real_required_block(self):
        receipt,state=run_kernel_spring_smoke()
        self.assertEqual(receipt['initial_hands_private_for_reproduction'],{
            'USA':[35,66,64,58],'CSA':[17,16,98,61]})
        self.assertEqual(len(receipt['normal_plays']),8)
        self.assertEqual(state.normal_round,{'USA':4,'CSA':4})
        self.assertEqual(state.strategy_round,8)
        self.assertEqual([r['phase'] for r in receipt['phase_sequence']],
            ['capital_relocation','political_pc','political_state','political_weariness','attrition','turn_end'])
        self.assertEqual((state.turn,state.phase),(2,'reinforcement_A_USA'))
        self.assertEqual((state.total_infantry('USA'),state.total_infantry('CSA')),(18,12))
        self.assertEqual(state.spaces['Washington, DC'].infantry['USA'],4)
        self.assertEqual(state.spaces['Manassas'].infantry['CSA'],2)
        self.assertEqual(state.sw,{'USA':{'value':103,'direction':'+'},'CSA':{'value':100,'direction':'+'}})
        self.assertEqual(state.hands,{'USA':[],'CSA':[]})
        self.assertEqual(set(state.deck.discard),{35,17,66,16,64,98,58,61})
        self.assertEqual((len(state.deck.draw_pile),len(state.deck.discard),len(state.deck.removed)),(122,8,0))
        self.assertEqual((state.deck.draws,state.deck.shuffle_count),(8,1))
        self.assertFalse(state.game_over);self.assertIsNone(state.result)
        self.assertEqual((receipt['complete_games'],receipt['completed_bot_turns']),(0,0))
        self.assertEqual(receipt['next_required_blocker']['subsystem'],'phase_driver')
        self.assertEqual(receipt['next_required_blocker']['details']['phase'],'reinforcement_A_USA')
        attrition=next(x['receipt']['details'] for x in receipt['phase_sequence'] if x['phase']=='attrition')
        washington=next(x for x in attrition['supply_checks'] if x['space']=='Washington, DC')
        self.assertEqual(washington['result']['status'],'supplied')
        self.assertEqual(washington['result']['path'],('Washington, DC','Annapolis'))
        self.assertFalse(washington['result']['evidence']['coastal_OOS_immunity_used_as_LOC'])
        state.validate()
        repeated,again=run_kernel_spring_smoke()
        self.assertEqual(receipt,repeated)
        self.assertEqual(state.canonical_hash(),again.canonical_hash())
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'turn_integration.json').write_text(json.dumps(receipt,indent=2)+'\n')
        (OUT/'turn_integration_state.json').write_text(json.dumps(state.to_dict(),indent=2)+'\n')


if __name__=='__main__':unittest.main(verbosity=2)
