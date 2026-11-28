"""Nine frozen-protocol departure-choice fixtures; no games or new seeds.

Actual rule validators bind candidates, independent projections conserve the
existing pieces, and specified CRT/PC components expose source benefits. No
variant is supplied to an actor or written into the baseline pilot.
"""
from pathlib import Path
from datetime import datetime,timezone
from dataclasses import asdict
from copy import deepcopy
import hashlib,json,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState,RulesBlocked
from src.simulation.graph import MapGraph
from src.simulation.military import prepare_military_move
from src.simulation.reorganization import prepare_reorganization,GeneralTransfer
from src.simulation.supply import SupplyResolver
from src.simulation.naval import NavalResolver
from src.simulation.state_control import resolve_state_control
from src.combat import Battle,forecast,resolve_roll

PROTOCOL_SHA="35fd0efc5b73c0e66c7ecf5738ba5908f7bc063de2258a3d49a0db66a76582bb"


def main():
    outdir=ROOT/"evidence/pass19";protocol=outdir/"departure_protocol.json"
    assert hashlib.sha256(protocol.read_bytes()).hexdigest()==PROTOCOL_SHA
    p=json.loads(protocol.read_text());assert p["fixture_experiments_completed_at_freeze"]==0
    assert hashlib.sha256((outdir/"departure_hypothesis_frozen.md").read_bytes()).hexdigest()==p["hypothesis_text_sha256"]
    base=WorldState.from_dict(json.loads((ROOT/"evidence/pass13/operator_pilot/private_after_026.json").read_text()))
    graph=MapGraph.load();cards={c["number"]:c for c in json.loads((ROOT/"data/module_cards.json").read_text())}
    rows=[];checks=[];attempts=0
    def check(name,v):
        assert v,name
        checks.append(name)
    def move_general(state,name,destination):
        g=state.generals[name];origin=g["space"]
        state.spaces[origin].generals.remove(name);state.spaces[destination].generals.append(name);g["space"]=destination
        army=state.spaces[origin].army
        if army:state.armies[army]["subordinates"]=[n for n in state.armies[army].get("subordinates",[]) if n!=name]
        army=state.spaces[destination].army
        if army and name!=state.armies[army]["commander"]:state.armies[army].setdefault("subordinates",[]).append(name)
    def project(state,name,destination,sp=0):
        result=state.clone();origin=result.generals[name]["space"];side=result.generals[name]["side"]
        move_general(result,name,destination);result.spaces[origin].infantry[side]-=sp;result.spaces[destination].infantry[side]+=sp
        result.validate()
        check("projection conserves pieces/cards "+name+origin+str(sp),result.total_infantry(side)==state.total_infantry(side) and asdict(result.deck)==asdict(state.deck))
        return result
    def edge_steps(route,modes):
        steps=[]
        for a,b,mode in zip(route,route[1:],modes):
            edges=[e for other,e in graph.structural_neighbors(a,mode=mode,turn=2,ordinary_strategy_round=True) if other==b]
            assert edges,(a,b,mode)
            steps.append({"action":"move","destination":b,"edge_id":edges[0]["source_record_id"],"mode":mode})
        return steps
    def legal_pair(label,state,side,card,name,rg_route,rg_mode,cp_route,cp_modes):
        nonlocal attempts
        state.validate();state.current_side=side;state.phase="strategy";before=state.canonical_hash()
        rsteps=edge_steps(rg_route,[rg_mode]*(len(rg_route)-1));csteps=edge_steps(cp_route,cp_modes)
        result={"case":label,"side":side,"selected_card":card,"selected_ops":cards[card]["ops"],"general":name,"origin":rg_route[0],"destination":rg_route[-1],"reorganization_route":list(rg_route),"Corps_route":list(cp_route)}
        for key,fn in [("general_only",lambda:prepare_reorganization(state,graph,side,card,[GeneralTransfer(name,tuple(rg_route),tuple(s["edge_id"] for s in rsteps),rg_mode)])),("Corps_with_one",lambda:prepare_military_move(state,graph,side,card,kind="CORPS",commander=name,infantry=1,steps=csteps,cavalry=(),companions=()))]:
            attempts+=1
            try:
                plan=fn()
                #Military preparation binds composition but defers some source
                #support checks until actual displacement. Independently check
                #the completed reference placement as well, not just its token.
                trial=state.clone();origin=trial.generals[name]["space"];move_general(trial,name,rg_route[-1])
                if key=="Corps_with_one":trial.spaces[origin].infantry[side]-=1;trial.spaces[rg_route[-1]].infantry[side]+=1
                trial.validate()
                result[key]={"legal_preparation":True,"movement_steps":len(rg_route)-1 if key=="general_only" else len(csteps),"reference_organization_valid":True}
            except (ValueError,RulesBlocked) as exc:result[key]={"legal_preparation":False,"error_type":type(exc).__name__,"reason":str(exc)}
            check("pure candidate leaves fixture unchanged "+label+key,state.canonical_hash()==before)
        return result
    def eligibility(state,side,card,name,pair,*,guard=0,needed_pc=False,route_screen=True):
        source=state.spaces[state.generals[name]["space"]]
        cheapest=min(cards[n]["ops"] for n in state.hands[side] if n not in {81,82})
        return (source.infantry[side]==1 and source.generals==[name] and not source.cavalry and source.fort is None and not source.coastal_fort and source.army is None and not state.generals[name]["cavalry"] and not guard and not needed_pc and route_screen and cheapest==cards[card]["ops"] and pair["general_only"]["legal_preparation"] and pair["Corps_with_one"]["legal_preparation"])
    road=("Winchester, VA","Strasburg","Culpepper","Wilderness","Manassas")
    short=("Winchester, VA","Strasburg","Manassas")
    #1 Actual CSA witness, no actual player choices are replayed on the variant.
    r=legal_pair("actual_CSA026",base.clone(),"CSA",63,"J. Johnston",road,"road",short,("road","rail"))
    check("actual CSA both samecard candidates legal",r["general_only"]["legal_preparation"] and r["Corps_with_one"]["legal_preparation"])
    check("source preference qualifies actual CSA",eligibility(base,"CSA",63,"J. Johnston",r))
    keep=project(base,"J. Johnston","Manassas",0);withdraw=project(base,"J. Johnston","Manassas",1)
    check("actual different source destination counts",(keep.spaces["Winchester, VA"].infantry["CSA"],keep.spaces["Manassas"].infantry["CSA"])==(1,7) and (withdraw.spaces["Winchester, VA"].infantry["CSA"],withdraw.spaces["Manassas"].infantry["CSA"])==(0,8))
    f=forecast(Battle(6,1,5,0,attacker_force="corps"))
    pairs=[resolve_roll(Battle(6,1,5,0,attacker_force="corps"),a,d) for a in range(1,7) for d in range(1,7)]
    check("source1forces real attacker1 and defender1 losses allpairs",f["capture_pairs"]==36 and all(x["attacker_sp_before_retreat"]==5 and x["defender_sp_before_retreat"]==0 for x in pairs))
    r.update(proposed_preference=True,conditional_same_public_Pope6={"capture_pairs_with_garrison":36,"pairs":36,"CSA_losses_if_garrison":1,"USA_losses_if_garrison":1,"losses_if_empty_land_entry":{"CSA":0,"USA":0},"remaining_enemy_force_if_garrison":5,"remaining_enemy_force_if_empty":6,"warning":"Counterfactualopponentnotforcedtorepeatitsactualattack; noswingscoredasuniversaldominance"});rows.append(r)
    #2 Union rule-legal physical fixture, actual own twoOC13 vs cheaperones.
    u=base.clone();move_general(u,"Burnside","Frederick")
    #Protocol specifies an already staffed Baltimore destination. Its actual
    #026 count iszero, so relocateone existing Urbana infantry inthis fixture.
    u.spaces["Urbana"].infantry["USA"]-=1;u.spaces["Baltimore"].infantry["USA"]+=1
    u.current_side="USA";u.validate()
    r=legal_pair("Union_samecard_and_cheaper_reorg",u,"USA",13,"Burnside",("Frederick","Baltimore"),"rail",("Frederick","Baltimore"),("rail",))
    check("Union both same2OC candidates legal",r["general_only"]["legal_preparation"] and r["Corps_with_one"]["legal_preparation"])
    check("Union actualcheaper1OC blocks proposed preference",min(cards[n]["ops"] for n in u.hands["USA"])==1 and not eligibility(u,"USA",13,"Burnside",r))
    r.update(proposed_preference=False,reason="Same2OCcomponentcomparisonlegalbutactualUnionhandhascheaper1OCgeneral-onlypayment; donotmanufactureequalpricing",constructed=True);rows.append(r)
    #3 Other general support is literal legality, not a soft preference.
    c=base.clone();move_general(c,"Beauregard","Winchester, VA");c.validate()
    r=legal_pair("remaining_general_needs_SP",c,"CSA",63,"J. Johnston",road,"road",short,("road","rail"))
    check("remaining general blocks unaccompanied infantry withdrawal",r["general_only"]["legal_preparation"] and not r["Corps_with_one"]["legal_preparation"] and not eligibility(c,"CSA",63,"J. Johnston",r));r.update(proposed_preference=False,constructed=True);rows.append(r)
    #4 Current national capital marker at source: ordinary guard isoneinfantry.
    c=base.clone();c.capitals["CSA"]="Winchester, VA";c.validate()
    r=legal_pair("capital_guard",c,"CSA",63,"J. Johnston",road,"road",short,("road","rail"))
    check("physicalwithdrawallegalbutcapitalsoftguardblocks",r["Corps_with_one"]["legal_preparation"] and not eligibility(c,"CSA",63,"J. Johnston",r,guard=1));r.update(proposed_preference=False,guard=1,constructed=True);rows.append(r)
    #5 Real extra fort counter is conserved; zeroSPfort isnot removedforfree.
    c=base.clone();c.spaces["Winchester, VA"].fort="CSA";c.available_forts["CSA"]-=1;c.validate()
    r=legal_pair("field_fort_source",c,"CSA",63,"J. Johnston",road,"road",short,("road","rail"))
    ff=forecast(Battle(6,1,5,2,defender_fort=True,attacker_force="corps"))
    check("fort supplies battle/capture benefit whileemptyfortlandentryautomatic",ff["capture_pairs"]<36 and not eligibility(c,"CSA",63,"J. Johnston",r))
    r.update(proposed_preference=False,conditional_capture_pairs_with_oneinfantry_fort=ff["capture_pairs"],empty_fort_land_entry="6.81automaticcapture; realcounterSWconsequencesnotquantifiedhere",constructed=True);rows.append(r)
    #6 SourceArmy command isprotected in both actualfunctions.
    c=base.clone();name="Army of Northern Virginia";c.spaces["Winchester, VA"].army=name;c.armies[name]={"side":"CSA","space":"Winchester, VA","commander":"J. Johnston","subordinates":[],"cavalry":[],"elite":0};c.validate()
    r=legal_pair("Army_protected_commander",c,"CSA",63,"J. Johnston",road,"road",short,("road","rail"))
    check("protectedArmycommand blocksbothcandidatefunctions",not r["general_only"]["legal_preparation"] and not r["Corps_with_one"]["legal_preparation"] and not eligibility(c,"CSA",63,"J. Johnston",r));r.update(proposed_preference=False,constructed=True);rows.append(r)
    #7 Card-zone swap isonlyaconstructedfixture; all130identitiespreserved.
    c=base.clone();c.hands["CSA"].remove(115);c.deck.discard.append(115);c.deck.discard.remove(50);c.hands["CSA"].append(50);c.validate()
    r=legal_pair("cheaper_CSA_reorganization",c,"CSA",50,"J. Johnston",road,"road",short,("road","rail"))
    check("oneOCreorglegalbutoneOCJohnstonCorpsnotpayable",r["general_only"]["legal_preparation"] and not r["Corps_with_one"]["legal_preparation"] and not eligibility(c,"CSA",50,"J. Johnston",r));r.update(proposed_preference=False,constructed=True,cardzone_swap="50fromdiscardtohand,115fromhandtodiscard; noadditionalcardornewshuffle");rows.append(r)
    #8 SourcePC protection survivesonlyifitsinfantryactuallyremains.
    c=base.clone()
    c.spaces["Grafton"].infantry["USA"]-=5;c.spaces["Washington, DC"].infantry["USA"]+=4;c.spaces["Urbana"].infantry["USA"]+=1
    move_general(c,"Burnside","Washington, DC");move_general(c,"Buell","Washington, DC")
    c.spaces["Winchester, VA"].infantry["CSA"]-=1;c.spaces["Grafton"].infantry["CSA"]+=1;move_general(c,"J. Johnston","Grafton")
    c.state_control["West Virginia"]=None;c.border_first_control["West Virginia"]=None
    for n,s in c.spaces.items():
        if s.state=="West Virginia":s.pc="USA" if n in {"Charleston, WV","Parkersburg","Weston","Lewisburg"} else "CSA" if n in {"Grafton","Franklin, WV"} else None
    c.validate();rg=("Grafton","Franklin, WV","Strasburg","Culpepper","Wilderness","Manassas");cp=("Grafton","Franklin, WV","Strasburg","Manassas")
    r=legal_pair("PC_retention_first_control",c,"CSA",63,"J. Johnston",rg,"road",cp,("road","road","rail"))
    check("PC garrison both departurefunctions physicallylegal",r["general_only"]["legal_preparation"] and r["Corps_with_one"]["legal_preparation"])
    phase_controls=[]
    for amount in (0,1):
        end=project(c,"J. Johnston","Manassas",amount)
        for side in ("USA","CSA"):end.deck.discard+=end.hands[side];end.hands[side]=[]
        end.phase="political_state";end.current_side=None;end.validate();resolve_state_control(end,mississippi_control=False)
        phase_controls.append(end.spaces["Grafton"].control)
    check("realfirstUnioncontrol retainsoccupiedCSAmarkeronly",phase_controls==["CSA","USA"] and not eligibility(c,"CSA",63,"J. Johnston",r,needed_pc=True))
    r.update(proposed_preference=False,source_control_after_actual_component={"general_only":"CSA","Corps_withdrawal":"USA"},constructed=True,scope="Constructedendturncomponent; allheldcardssenttodiscard,nocompletegamehistoryclaimed");rows.append(r)
    #9 Generalalone remainsnoninterceptable; transportingSPusesexistingscreen.
    c=base.clone();c.spaces["Grafton"].infantry["USA"]-=5;c.spaces["Franklin, WV"].infantry["USA"]+=5;move_general(c,"Burnside","Franklin, WV");move_general(c,"Buell","Franklin, WV");c.validate()
    r=legal_pair("Corps_route_interception",c,"CSA",63,"J. Johnston",road,"road",short,("road","rail"))
    check("publicfiveSPinterceptoradjacenttoStrasburg",any(n=="Strasburg" for n,e in graph.structural_neighbors("Franklin, WV",mode="land",turn=2,ordinary_strategy_round=True)))
    bad=forecast(Battle(1,5,c.generals["J. Johnston"]["offense"]+2,7,attacker_force="corps"))
    check("interceptedCorpsfailsanyvoluntarygateevengivenextra2",bad["capture_pairs"]==0 and not eligibility(c,"CSA",63,"J. Johnston",r,route_screen=False))
    r.update(proposed_preference=False,conditional_interception_capture_pairs=0,general_only_noninterceptable=True,constructed=True);rows.append(r)
    check("exactninefrozencasesexecuted",[r["case"] for r in rows]==p["planned_fixture_cases"] and len(rows)==9)
    check("protocolstillunchangedafterfixtures",hashlib.sha256(protocol.read_bytes()).hexdigest()==PROTOCOL_SHA)
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"protocol_sha256":PROTOCOL_SHA,"fixture_cases":len(rows),"candidate_legal_preparation_attempts":attempts,"contracts_passed":len(checks),"checks":checks,"rows":rows,"actual_seed_reused":base.seed,"new_seeds":[],"completed_games":0,"no_baseline_source_choices_or_actor_messages_changed":True,"adopted":False,
      "result":"Deferautomaticruleadoption. NarrowpreferencecanrelocatetheactualCSA1SPsafelybutisnotdominance: source1SPforcesanenemy1SPloss; withdrawalavoidsbothcasualtiesandstrengthensbothsurvivingforcesatdifferentlocations.",
      "minimum_wording_candidate":"Experimental only: when a general-only move and a Corps move reach the same command objective with the same card, prefer taking the sole infantry only if no other general, cavalry, Army or fort remains, no cheaper general-only payment exists, the infantry has no guard, PC-retention or useful screening/battle duty, and the Corps route passes the existing screen. Otherwise keep the ordinary comparison.",
      "administration":"Oneextraexceptioncheckforanalreadycomparedsame-sourcepair; noextraenemyactivationsearchorCRTtablewhenexistingroutescreenisclear. RecognizingneededPC/source-delaybenefitsstillrequiresjudgment; rulemustnotbeclaimedautomaticbestplay.",
      "omissions":["Noalternatefullturnorcampaignandnoopponentreoptimization","ActualPope6same-responsecomparisonconditionalonly; enemycanchooseadifferentactiononadifferentboard","CounterfactualfortSWtransactionsandfutureArmycreation/attritioneffectsnotquantified","Constructedphysicalpositionsandcard-zonevariantnotclaimedhistoricallyreachablefromtheactualdeal","Unionactualhandcontrolhascheaperreorganization; nopositiveUnionlive-handpreferencevalidated","Preparationsandreferenceprojectionsnotfullresponseexecutions; interceptedbranchrepresentedbyconditionalCRT","NoStrengthorwinrateestimate"],
      "source_hashes":{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in ["src/simulation/military.py","src/simulation/reorganization.py","src/simulation/state_control.py","src/combat.py","docs/FORCE_PROCEDURE.md","evidence/pass19/departure_protocol.json","evidence/pass19/departure_hypothesis_frozen.md"]}}
    (outdir/"departure_results.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"fixture_cases":len(rows),"legal_preparation_attempts":attempts,"contracts_passed":len(checks),"adopted":False,"completed_games":0}))


if __name__=="__main__":main()
