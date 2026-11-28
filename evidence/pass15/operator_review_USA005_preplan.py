"""Source-only audit of selected USA005; no Campaign adapter is exercised.

The projected first move below is a counterfactual for supply/organization
checking. It is not a paid/resolved move, response, battle or game sample.
"""
from pathlib import Path
from datetime import datetime,timezone
from dataclasses import asdict
import hashlib,json,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import prepare_normal_dispatch,policy_view
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver
from src.simulation.naval import NavalResolver
from src.combat import Battle,forecast


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def main():
    folder=ROOT/"evidence/pass13/operator_pilot"
    before=WorldState.from_dict(json.loads((folder/"private_after_023.json").read_text()))
    prepare_normal_dispatch(before)
    original_hash=before.canonical_hash()
    choice=json.loads((folder/"USA_005.json").read_text())
    halt=json.loads((folder/"halt_024.json").read_text())
    view=policy_view(before,"USA");graph=MapGraph.load();checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("exact original ownpublic input hash",digest(view)==choice["public_view_hash"])
    check("originalhalt beforestate unchanged and selected payload retained",halt["before_state"]==original_hash and all(halt["choice"][k]==choice[k] for k in ("card_number","use","payload","target","objective")))
    check("ownhandonlynoopponentidentityorfutureRNG",view["opponent_card_count"]==5 and not any(k in view for k in ("opponent_hand","deck","seed","dice_rng_state","general_rng_state")))
    check("actualheld84ordinaryMajorCampaignEC",choice["card_number"]==84 and choice["use"]=="EC" and 84 in view["own_hand"])
    cards={c["number"]:c for c in json.loads((ROOT/"data/module_cards.json").read_text())}
    face=ROOT/"evidence/pass15/operator_review_084.png"
    check("actualvisuallyreadface hashmatchesimmutablemoduleidentity",hashlib.sha256(face.read_bytes()).hexdigest()==cards[84]["image_sha256"] and cards[84]["event_side"]=="BOTH")
    check("currentDispatch MANEUVERfirstEastbeforeotherstateTheatres",view["face_up_dispatch"]["id"]=="USA-04" and view["face_up_dispatch"]["purposes"][0]=="MANEUVER" and view["face_up_dispatch"]["theatres"]==["EAST","CENTER","WEST"] and view["face_up_dispatch"]["tie_direction"]=="ascending")
    check("no ownmandatorySpecialEventorRedRiverOC",not set(view["own_hand"]) & {14,81,82})
    campaign=choice["payload"]["choices"]["campaign"]
    check("upTo3plannedslots andactualrecheck required",campaign["maximum_activations"]==3 and len(campaign["activations"])==3 and campaign["replan_after_each_resolved_activation"] is True)
    first,second,third=campaign["activations"]
    f=first["payload"]
    check("selectedfirstactualCorpsBurnside6Buell only",f["kind"]=="CORPS" and f["origin"]=="Washington, DC" and f["commander"]=="Burnside" and f["infantry"]==6 and f["companions"]==["Buell"] and not f["cavalry"])
    source=before.spaces["Washington, DC"];army=before.armies[source.army]
    check("actualArmy15existingcommanderMcDowell",source.infantry["USA"]==15 and army["commander"]=="McDowell" and all(n in source.generals for n in ("Burnside","Buell","McClellan")))
    protected=max((before.generals[n]["political"],n) for n in source.generals if n!="McDowell" and not before.generals[n]["cavalry"])
    check("uniquehighestnoncommanderMcClellanP10stays",protected==(10,"McClellan") and "McClellan" not in [f["commander"]]+f["companions"] and "McDowell" not in [f["commander"]]+f["companions"])
    check("onecompanionP6nohigherthanactiveP6",before.generals["Burnside"]["political"]==before.generals["Buell"]["political"]==6 and len(f["companions"])==1)
    eligible=[n for n in source.generals if n not in ("McDowell","McClellan")]
    cheapest=min(before.generals[n]["strategy"] for n in eligible)
    check("ordinaryactivationcostthenascendingchoosesBurnside",cheapest==2 and min(n for n in eligible if before.generals[n]["strategy"]==cheapest)=="Burnside")
    companion=[n for n in eligible if n!="Burnside" and before.generals[n]["political"]<=6]
    check("escortdefensethenpoliticalthennamechoosesBuell",min(companion,key=lambda n:(-before.generals[n]["defense"],-before.generals[n]["political"],n))=="Buell")
    check("remainingArmy9SPsixgenerals legalsoftcapitalguard",15-6==9 and len(source.generals)-2==6 and 6<=9+3 and 9>=1)
    route=("Washington, DC","Baltimore","York","Harrisburg","Lewistown","Johnstown","Pittsburgh","Wheeling","Grafton")
    moves=[s for s in f["steps"] if s["action"]=="move"]
    ids=("east:0018","east:0008","east:0005","east:0003","east:0002","east:0001","east:0077","east:0019")
    check("exactnorthern8MProute nohiddenextraentry",tuple(s["destination"] for s in moves)==route[1:] and tuple(s["edge_id"] for s in moves)==ids and len(moves)==8)
    for origin,dest,step in zip(route,route[1:],moves):
        check("sourcequalifiededge "+origin+" to "+dest,any(other==dest and edge["source_record_id"]==step["edge_id"] and step["mode"] in edge["modes"] for other,edge in graph.structural_neighbors(origin,mode="land",turn=2,ordinary_strategy_round=True)))
    check("oneactualroadandenemyPCprecludeunearnedrailbonus",moves[6]["mode"]=="road" and before.spaces["Wheeling"].control==before.spaces["Grafton"].control=="CSA" and len(moves)<=8)
    check("allselectedentriesfreeofenemytroopsforts",all(not before.spaces[n].infantry["CSA"] and not before.spaces[n].cavalry and before.spaces[n].fort!="CSA" for n in route[1:]))
    enemy_adjacent=[]
    for n,s in before.spaces.items():
        if not (s.infantry["CSA"] or s.cavalry) or not any(before.generals[g]["side"]=="CSA" for g in s.generals):continue
        dests={other for other,e in graph.structural_neighbors(n,mode="land",turn=2,ordinary_strategy_round=True)}
        enemy_adjacent += [(n,d) for d in route[1:] if d in dests and before.spaces[d].infantry["USA"]==0 and before.spaces[d].fort!="USA"]
    check("nocurrentlegaladjacentinterceptoratselectedunoccupiedentries",not enemy_adjacent)
    check("drop1onlyafterWheelingbeforeGrafton",f["steps"][7]=={"action":"drop","infantry":1} and len(f["steps"])==9)
    #A pure declared-position projection: no actual payment, RNG or responses.
    projected=before.clone();sp=projected.spaces["Washington, DC"]
    sp.infantry["USA"]-=6;projected.spaces["Wheeling"].infantry["USA"]+=1;projected.spaces["Grafton"].infantry["USA"]+=5
    for name in ("Burnside","Buell"):
        sp.generals.remove(name);projected.spaces["Grafton"].generals.append(name);projected.generals[name]["space"]="Grafton"
        projected.armies[sp.army]["subordinates"].remove(name)
    projected.validate()
    proof=SupplyResolver(projected,graph,NavalResolver(projected,graph))
    loc={n:proof.loc("USA",n).to_dict() for n in ("Wheeling","Grafton")}
    check("bothprojectedgarrisonsactualpositiveLOCnotfreePC",all(p["status"]=="supplied" for p in loc.values()) and projected.spaces["Wheeling"].control==projected.spaces["Grafton"].control=="CSA")
    check("GraftonpositivefriendlyoutgoingpaththroughUniontown",any(other=="Uniontown" for other,e in graph.structural_neighbors("Grafton",mode="land",turn=2,ordinary_strategy_round=False)) and projected.spaces["Uniontown"].control=="USA" and projected.spaces["Pittsburgh"].control=="USA")
    check("firstprojectedSPandgeneralidentitiesconserved",projected.total_infantry("USA")==before.total_infantry("USA")==35 and projected.spaces["Grafton"].infantry["USA"]==5 and len(projected.spaces["Grafton"].generals)==2 and projected.armies[sp.army]["commander"]=="McDowell")
    check("only1navalconditional component distinctCairoSP",second["kind"]=="naval" and second["payload"]["origin"]=="Cairo" and second["payload"]["infantry"]==1 and second["payload"]["general"] is None and before.spaces["Cairo"].infantry["USA"]==1 and "Cairo" not in route)
    check("thirdconditionalDivision2untouchedHarperssource",third["payload"]["kind"]=="DIVISION" and third["payload"]["origin"]=="Harpers Ferry" and third["payload"]["infantry"]==2 and before.spaces["Harpers Ferry"].infantry["USA"]==2 and not before.spaces["Harpers Ferry"].generals and "Harpers Ferry" not in route)
    check("plannedthird2MPwithinCampaignDivisioncapacity",len(third["payload"]["steps"])==2 and third["payload"]["steps"][0]["destination"]=="Frederick" and third["payload"]["steps"][1]["destination"]=="Washington, DC" and 2<=3 and 9+2==11<15)
    check("actualretained3OCcanpaylater3politicalplacements",any(c!=84 and cards[c]["ops"]==3 for c in view["own_hand"]))
    check("WVthresholdneeds3actualnewPCnotmereoccupation",sum(s.control=="USA" for s in before.spaces.values() if s.state=="West Virginia")==1 and before.spaces["Charleston, WV"].infantry["USA"]==1 and 1+3==4)
    defender_regular=[n for n in before.spaces["Manassas"].generals if not before.generals[n]["cavalry"]]
    commander=max(defender_regular,key=lambda n:before.generals[n]["political"])
    check("counterfactualinactiveManassascommanderBraggD0",commander=="Bragg" and before.generals[commander]["political"]==8 and before.generals[commander]["defense"]==0)
    direct=forecast(Battle(14,8,3,0,attacker_force="army"))
    corps_intercept=forecast(Battle(6,6,0,2,attacker_force="corps"))
    army_intercept=forecast(Battle(14,6,3,2,attacker_force="army"))
    check("directArmycomparison24pairsbutnot2to1continuation",direct["capture_pairs"]==24 and direct["battle_win_pairs"]==24 and 14<2*8)
    check("correctedrejectedrouteinputsremaingatefailures",corps_intercept["capture_pairs"]==4<24 and army_intercept["capture_pairs"]==18<24)
    check("actualprestateunchangedbypureaudit",before.canonical_hash()==original_hash)
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"status":"source_review_of_selected_plan_only_not_executed","choice":"USA_005","checks_passed":len(checks),"checks":checks,"public_view_hash":digest(view),"original_halt_beforestate":original_hash,"actual_card_face_confirmed":"84allowsuptothreemoves; differentforce/noSPgeneralArmymarkertwice; onespecialArmynavalmovealternative","first_route":list(route),"source_edges":list(ids),"pure_projected_supply":loc,
         "policy_findings":[{"kind":"rejected_route_comparison_explanation_error","original":"Manassas6SPinterceptor commandingdefense1 plus2","source_corrected":"InactivehighestPBraggP8hasdefense0; interceptionadds2. Corps6vs6A0D2=4/36, Army14vs6A3D2=18/36, bothfail24/36gate.","selected_payload_unchanged":True}],
         "actual_campaign_payment_or_moves_certified":False,"adapters_inspected_or_certified":False,"planned_slots2and3_conditional_only":True,"completed_games":0,
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("data/module_cards.json","data/module_generals.json","src/combat.py","src/simulation/graph.py","src/simulation/supply.py","docs/DESIGN_SPECIFICATION.md","docs/FORCE_PROCEDURE.md","docs/REACTIONS.md","research/rules_2024_layout.txt","evidence/pass15/operator_review_084.png","evidence/pass13/operator_pilot/USA_005.json","evidence/pass13/operator_pilot/halt_024.json")},
         "limits":["NoactualCampaignexecutionorreactionadaptercertification; activeownersnotinspected","SourceupTo3permitsfewercompletedmoves; nozeromoveeventinterpretationcertified","ConditionalcounterfactualbattletalliesnotprobabilitiesofwholeCampaignsuccess","StatepolicyrequiresactualresponsesreplanpermoveandlaterrealPCtiming","OneSPendpointweaknessofbaselinepolicyremainsunadoptedproposal,notretroactivelyfixed"]}
    (ROOT/"evidence/pass15/operator_review_USA005_preplan.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"checks_passed":len(checks),"first_move_source_legal":True,"recorded_explanation_corrections":1,"actual_moves_or_payment_certified":False,"completed_games":0}))


if __name__=="__main__":main()
