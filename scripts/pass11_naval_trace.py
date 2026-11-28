#!/usr/bin/env python3
"""Two constructed bot-selected naval/political plays, not a turn or campaign.

The operator supplies map/LOC/event legality. Actual policy.py chooses among
bounded candidates; combat.py resolves the one real coastal-fort battle.
Independent literal small-CRT rows check all36pairs. No Strategy draw is modeled.
"""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.policy import PublicContext,Candidate,DispatchDeck,load_cards,load_dispatches,choose
from src.combat import Battle,forecast,resolve_roll
from src.phase_math import StrategicWill,apply_gain,apply_loss

OUT=ROOT/'evidence/pass11/naval_trace.json'
checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
def digest(p):return sha256(p.read_bytes()).hexdigest()

def main():
    cards=load_cards(); ds={d['id']:d for d in load_dispatches()}
    deck=DispatchDeck('USA',6)
    prior_dispatches=[deck.reveal() for _ in range(4)]
    first=deck.reveal()
    check('Actual held cards12/15/17 are3/1/3OC and all CSA events',
          [(cards[n]['ops'],cards[n]['event_side']) for n in (12,15,17)]==[(3,'CSA'),(1,'CSA'),(3,'CSA')])
    ctx=PublicContext('USA',(12,15,17),strategy_round=4,cards_left=3,opponent_cards_left=0)
    battle=Battle(2,0,4,2,defender_fort=True,naval=True,attacker_force='division')
    f=forecast(battle)
    check('TwoSP ungarrisoned-coastal-fort battle is small',f['battle_size']=='small')
    # Independently transcribed printed small columns, not imported engine CRT.
    defender_loss_column=(0,0,0,1,1,1,1,1,1,1)
    attacker_loss_column=(0,1,1,1,1,1,1,1,1,2)
    independent=[]
    for a in range(1,7):
      for d in range(1,7):
        raw_a=attacker_loss_column[d+2-1]
        raw_d=defender_loss_column[min(10,a+4)-1]
        #6.81 ungarrisonedfort loses ties to survivingSP;7.31 zeroSPfort maximum1loss.
        survivor=2-min(1,raw_a)
        assert raw_a==raw_d==1 and survivor==1
        r=resolve_roll(battle,a,d)
        assert r['battle_winner']=='attacker' and r['occupation']=='attacker'
        assert r['attacker_sp_before_retreat']==survivor and r['defender_sp_before_retreat']==0
        assert not r['may_continue_before_other_checks'] and not r['mutual_elimination_rescue']
        independent.append({'a':a,'d':d,'raw_loss_a':raw_a,'raw_loss_d':raw_d,'survivor_a':survivor})
    check('All36joint pairs independently capture with exactly1 survivingSP',len(independent)==36 and f['capture_pairs']==36)
    check('All36joint pairs stop naval movement',f['attacker_continuation_pairs']==0)
    one=forecast(Battle(1,0,4,2,defender_fort=True,naval=True,attacker_force='division'))
    check('OneSP alternative never survives or captures',one['capture_pairs']==0 and one['attacker_alive_pairs']==0)
    candidates=[]
    for target,theatre in [('Fort Fisher','EAST'),('Fort Pulaski','CENTER')]:
      for n in (12,17):
        candidates.append(Candidate(id=f'naval-{target}-{n}',purpose='NAVAL',card_number=n,use='OC',
          target=target,theatre=theatre,legal=True,minimum_ops=3,tier=4,plays_to_benefit=2,
          known_sw_benefit=3,infantry_exposed=2,requires_battle=True,favorable_pairs=36,
          prospect_outcome='capture_and_survive'))
    candidates.append(Candidate(id='pc-Falmouth-15',purpose='POLITICS',card_number=15,use='OC',
        target='Falmouth',theatre='CENTER',legal=True,tier=6,plays_to_benefit=1))
    selected1,report1=choose(ctx,ds[first],candidates)
    check('Actual policy selects NAVAL under USA02 before useful unrelatedPC',selected1.purpose=='NAVAL')
    check('Actual theatre order chooses FisherEast over PulaskiCenter',selected1.target=='Fort Fisher')
    check('Actual equal3OC payment tie spends12 and retains17',selected1.card_number==12)
    check('First action spends exactlyone3OC',cards[selected1.card_number]['ops']==3)
    # A recorded die pair, no dice RNG or post-selection sample search.
    roll=resolve_roll(battle,1,2)
    check('Recorded1/2 dice give modified5/4 and CRT1/1',
       (roll['attacker_modified'],roll['defender_modified'],roll['raw_crt_against_attacker'],roll['raw_crt_against_defender'])==(5,4,1,1))
    check('No general casualty window on recordedroll and no generals present',not roll['possible_general_casualty_window'])
    after_landing={
      'hand':[15,17],'opponent_cards_left':0,'normal_plays_spent':1,
      'objective':'Fort Fisher','objective_plays_remaining':1,
      'infantry':{'Fort Monroe':0,'Fort Fisher':1,'Fort Pulaski':0},
      'pcs':{'Fort Monroe':'USA','Fort Fisher':'CSA','Fort Pulaski':'CSA','Wilmington':'CSA','Savannah':'CSA'},
      'sw':{'USA':{'value':98,'direction':'-'},'CSA':{'value':100,'direction':'+'}},
      'wilmington_open_blockade_port':True,'naval_entry_into_wilmington_allowed':False,
      'naval_movement_stopped':True,'casualties':{'USA':1,'CSA':0},'strategy_discard':[12]
    }
    check('LandingledgerFisherSPmatchesactualCRTsurvivor',after_landing['infantry']['Fort Fisher']==roll['attacker_sp_before_retreat'])
    check('LandingledgercasualtymatchesactualCRTloss',after_landing['casualties']['USA']==2-roll['attacker_sp_before_retreat'])
    check('LandingSP ledger conserves twooriginalSP less oneactualcasualty',sum(after_landing['infantry'].values())==2-1)
    check('Ungarrisoned permanentMonroe remainsUnioncontrolled after emptying',after_landing['pcs']['Fort Monroe']=='USA' and after_landing['infantry']['Fort Monroe']==0)
    check('Landing doesnot flipFisherPC oropenWilmington',after_landing['pcs']['Fort Fisher']=='CSA' and not after_landing['naval_entry_into_wilmington_allowed'])
    check('Smalllandingbattle changesneitherSW',after_landing['sw']['USA']['value']==98 and after_landing['sw']['CSA']['value']==100)
    second=deck.reveal()
    check('Actual seed6 setupresponse pluspriornormal1to3 thennormal4and5 reveals',prior_dispatches+[first,second]==['USA-19','USA-03','USA-16','USA-09','USA-02','USA-01'])
    ctx2=PublicContext('USA',(15,17),strategy_round=5,cards_left=2,opponent_cards_left=0,
        objective='Fort Fisher',objective_plays_remaining=1)
    c2=[Candidate(id=f'pc-Fisher-{n}',purpose='POLITICS',card_number=n,use='OC',target='Fort Fisher',
      theatre='EAST',legal=True,tier=3,plays_to_benefit=1,known_sw_benefit=3) for n in (15,17)]
    c2.append(Candidate(id='pc-Falmouth-15',purpose='POLITICS',card_number=15,use='OC',
      target='Falmouth',theatre='CENTER',legal=True,tier=6,plays_to_benefit=1))
    selected2,report2=choose(ctx2,ds[second],c2)
    check('ActualnextDispatchUSA01 followsliveFisherobjective',selected2.target=='Fort Fisher')
    check('Actualnormalpoliticalplay usesheld15minimum1OC',selected2.card_number==15 and selected2.use=='OC')
    usa=apply_gain(StrategicWill(98,'-'),1);csa=apply_loss(StrategicWill(100,'+'),1)
    check('ActualfortcaptureUnion1+fortune2 gives101plus',usa==StrategicWill(101,'+'))
    check('ActualfortcaptureCSA1+fortune3 gives96minus',csa==StrategicWill(96,'-'))
    final=json.loads(json.dumps(after_landing))
    final.update(hand=[17],normal_plays_spent=2,objective=None,objective_plays_remaining=0,
       strategy_discard=[12,15],wilmington_open_blockade_port=False,naval_entry_into_wilmington_allowed=True)
    final['pcs']['Fort Fisher']='USA';final['sw']={'USA':asdict(usa),'CSA':asdict(csa)}
    check('PoliticalplayaddsnoSP/action/movement',final['infantry']==after_landing['infantry'] and final['normal_plays_spent']==2)
    check('Allrealheldcards accountedfor aftertwoplays',sorted(final['hand']+final['strategy_discard'])==[12,15,17])
    check('Opponentnormalcardsandunknownidentitiesnotused',ctx.opponent_cards_left==ctx2.opponent_cards_left==0)
    check('Fishercaptureopensapproach andclosesWilmingtonblockaderunnereligibility',not final['wilmington_open_blockade_port'] and final['naval_entry_into_wilmington_allowed'])
    check('No navalmove intoWilmington or sameactivationlandmove occurs',final['infantry']['Fort Fisher']==1 and final['normal_plays_spent']==2)
    check('Trace endswithoneunplayedStrategycard soNOTwholeturn',final['hand']==[17])
    source_paths=['src/policy.py','src/combat.py','src/phase_math.py','data/dispatch_decks.json','data/module_cards.json','data/rules_profile.json']
    result={'scope':'Two policy-selected constructed Union normalplays (onecomplete navalactivation plusone later normalpoliticalplay), NOT turn/campaign/fullrulesengine',
      'dispatch_rng':{'implementation':'Python random.Random viaactualDispatchDeck; NOT JavaScripthelper seed','seed':6,'fixture_seed_selection':'First matching seed enumerated0through6 for required fifth/sixth DispatchIDs02/01; no outcomes or strength used',
       'prior_observed_draws':prior_dispatches,'prior_draw_roles':['setupresponse','normalround1','normalround2','normalround3'],'observed_trace_draws':[first,second],
       'prior_play_limit':'EarlierStrategyplays/boardchanges outsideconstructedtrace; onlyrealDispatchdeckhistoryconsumed' },
      'strategy_cards':'Constructedactualheld12/15/17; no Strategyshuffle/draw oropponentidentityinput',
      'dice':{'method':'Predeterminedexplicit1/2 pair; no RNG orselected favorable sample','attacker':1,'defender':2},
      'source_authority':{'rules_sha256':'4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4',
       'map_member':'images/FTP map-2014C BR.png','map_sha256':'be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99',
       'visual_crop':{'box':[4650,1150,6500,3400],'review':'FortMonroe/Fisher/Pulaski printedcoastalforts, Fisher-Wilmington/Pulaski-Savannah association, seaaccess; no mapgraphinferred'},
       'supply_basis':'6.11 identifiescoastalfortsasports;6.61 and6.62.4 distinguishcoastalfortfromitsassociatedmainlandport;8.2 permitsportwithUnionnavalcontrolasUSS,8.1 excludesforceownspacePCrequirement. Strongerworkedexamplepp7-8 landsUnionSPinCSA-PCPulaski thenexplicitlyconvertsitasin-supplyinfantrywithoutinterveningPulaskiaction.8.3coastalimmunityALONEdoesnotestablishLOC.',
       'sections':['publishedexamplepp7-8','5.43','6.11-6.13','6.41-6.42','6.61','6.81-6.84','6.87','7.31-7.34','7.7-7.81','8.12-8.3','10.52','11.1','11.3A-D','12.3-12.4','12.11'],
       'same_core_battle':'Officialexamplep7alreadyreconstructedpass02; noveltyhereactualpolicyselection+normalOCpayment+secondnormalPCplay, NOTnewindependentofficialexample'},
      'constructed_public_facts':['Summer1863 normalUnionround; allfouroptionsOFF; currentUnioncapitalnotcapturedthisturn',
       'FortMonroeUnionPC exactly2infantry,noArmy/generals/cavalry; exactfieldpackage2,softguard0andnocommandfloor',
       'Noimmediatewin/defeat/capital/Armyoressentialgateemergency; nounrelatednearcomplete statethreshold',
       'Fisher/PulaskiCSAcoastalforts0SP,nogeneral/ironclad/torpedo/Hunley; associatedWilmington/SavannahCSAopenblockaderunnerportswithvalidCSALOCbeforecapture',
       'FortMonroehassupplyseaccess; routesgosolelybyseaTOtargetcoastalfort,neverbeyondenemyfort; noConfederatenavalweaponorAquiarestrictiononroute',
       'Noenemypublicforcecanlegallyintercept/enterrouteorendpointbeforethenextbotplay; nohumanresponsecardbecauseremaininghandcount0',
       'FalmouthneutralBorderStatespace,noPC/enemySP/fort; UnionmayplacePCthereunder11.3A,notstatecontrolthreshold',
       'Othermapstateandthreatsareexternalscreeningstipulations; nofullhistoricalreachabilityprooforcompletecandidateenumeration'],
      'initial':{'hand':[12,15,17],'opponent_cards_left':0,'objective':None,'objective_plays_remaining':0,
          'infantry':{'Fort Monroe':2,'Fort Fisher':0,'Fort Pulaski':0},'pcs':{'Fort Monroe':'USA','Fort Fisher':'CSA','Fort Pulaski':'CSA'},
          'sw':{'USA':{'value':98,'direction':'-'},'CSA':{'value':100,'direction':'+'}}},
      'first_candidates':[asdict(c) for c in candidates],'first_choice':asdict(selected1),'first_policy_receipt':report1,
      'battle':{'inputs':asdict(battle),'exact_forecast':forecast(battle,include_rolls=False),'independent_joint_pairs':independent,'recorded_roll_result':roll},
      'after_landing':after_landing,'second_candidates':[asdict(c) for c in c2],'second_choice':asdict(selected2),'second_policy_receipt':report2,'final':final,
      'checks':checks,'passed':len(checks),'failed':0,'source_hashes':{p:digest(ROOT/p) for p in source_paths},
      'limits':['No campaign/turn result orstrengthclaim','Legality/LOC/sourcefacts externallysupplied,notenginegenerated','No opponenthandinspection/Strategydeckfutureknowledge',
       'No attrition/reinforcement/fullPCphase resolved; futureblockadeeligibilityonly, noimmediatedeletedSPorblockedzoneSWpenalty',
       'Full2024physicalcard/mapartparityunverified; realcardconditionsprevail','36CRTpairchecks areconditionalnot36games']}
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'output':str(OUT),'passed':len(checks),'failed':0,'full_games':0,'source_hashes':result['source_hashes']}))
if __name__=='__main__':main()
