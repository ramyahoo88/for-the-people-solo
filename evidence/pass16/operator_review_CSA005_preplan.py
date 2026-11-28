"""Bounded independent review of corrected, still-unexecuted CSA005.

Only new Pass16 evidence is written. Preparation and projected positions never
pay a card or mutate the actual pilot. Frozen earlier reviews remain intact.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import prepare_normal_dispatch,policy_view
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver
from src.simulation.naval import NavalResolver
from src.simulation.military import prepare_military_move
from src.combat import Battle,forecast


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def main():
    folder=ROOT/"evidence/pass13/operator_pilot"
    b=WorldState.from_dict(json.loads((folder/"private_after_024.json").read_text()));prepare_normal_dispatch(b)
    before_hash=b.canonical_hash();view=policy_view(b,"CSA")
    choice=json.loads((folder/"CSA_005.json").read_text())
    original=json.loads((folder/"CSA_005_before_stuart_review.json").read_text())
    graph=MapGraph.load();checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("exactownpublichashsameforbothplannedchoices",digest(view)==choice["public_view_hash"]==original["public_view_hash"])
    check("noopponentidentityorRNGinactorinput",view["opponent_card_count"]==4 and not any(k in view for k in ("opponent_hand","seed","deck","dice_rng_state","general_rng_state")))
    check("actualCSA20SECUREfirstandnoactiveobjective",view["face_up_dispatch"]["id"]=="CSA-20" and view["face_up_dispatch"]["purposes"][0]=="SECURE" and b.objectives["CSA"]=={"target":None,"plays_remaining":0})
    check("originallegalJohnstonproposalretainednotexecuted",original["card_number"]==63 and original["payload"]["commander"]=="J. Johnston" and original["payload"]["infantry"]==1)
    payload=choice["payload"]
    check("correctedheld50OCindependentStuartonebrigade",choice["card_number"]==50 and choice["use"]=="OC" and 50 in view["own_hand"] and payload["kind"]=="CAVALRY" and payload["commander"]=="Stuart" and payload["infantry"]==0 and payload["cavalry"]==["Stuart"] and payload["companions"]==[])
    check("actualStuartStrategy1defense2notregularCorpsactivation",b.generals["Stuart"]["strategy"]==1 and b.generals["Stuart"]["defense"]==2 and b.generals["Stuart"]["cavalry"] is True and b.cavalry["Stuart"]["sp"]==1)
    cards={c["number"]:c for c in json.loads((ROOT/"data/module_cards.json").read_text())}
    check("50uniquelowestheldordinaryOCfor1activation",cards[50]["ops"]==1 and min(cards[n]["ops"] for n in view["own_hand"])==1 and [n for n in view["own_hand"] if cards[n]["ops"]==1]==[50])
    check("neitherordinary63nor50eventfiresinOCplan",original["use"]==choice["use"]=="OC" and cards[63]["event_side"]=="USA" and cards[50]["event_side"]=="CSA")
    route=("Manassas","Culpepper","Gordonsville","Hanover","Richmond")
    ids=("east:0022","east:0023","east:0039","east:0036")
    check("exactselected4friendlyrailentries",tuple(s["destination"] for s in payload["steps"])==route[1:] and tuple(s["edge_id"] for s in payload["steps"])==ids and all(s["mode"]=="rail" for s in payload["steps"]))
    for origin,dest,ident in zip(route,route[1:],ids):
        check("actualrailsource "+origin+" to "+dest,any(other==dest and e["source_record_id"]==ident and "rail" in e["modes"] for other,e in graph.structural_neighbors(origin,mode="land",turn=2,ordinary_strategy_round=True)))
    check("allfriendlyentriesnoenemySPfort",all(b.spaces[n].control=="CSA" and not b.spaces[n].infantry["USA"] and b.spaces[n].fort!="USA" for n in route))
    check("noillegalCavalrypickupdropinfantryorgeneral",all(s["action"]=="move" for s in payload["steps"]) and len(route)-1==4<=10)
    interceptors=[]
    for n,s in b.spaces.items():
        if not (s.infantry["USA"] or any(b.cavalry[c]["side"]=="USA" for c in s.cavalry)) or not any(b.generals[g]["side"]=="USA" for g in s.generals):continue
        dests={other for other,e in graph.structural_neighbors(n,mode="land",turn=2,ordinary_strategy_round=True)}
        interceptors += [(n,d) for d in route[1:] if d in dests and not b.spaces[d].infantry["CSA"] and b.spaces[d].fort!="CSA"]
    check("nocurrentlegaladjacentUnioninterceptor",not interceptors)
    check("originalRichmondinfantryfortretained",b.spaces["Richmond"].infantry["CSA"]==1 and b.spaces["Richmond"].fort=="CSA" and not b.spaces["Richmond"].generals and b.capitals["CSA"]=="Richmond")
    projected=b.clone()
    projected.spaces["Manassas"].cavalry.remove("Stuart");projected.spaces["Manassas"].generals.remove("Stuart")
    projected.spaces["Richmond"].cavalry.append("Stuart");projected.spaces["Richmond"].generals.append("Stuart")
    projected.cavalry["Stuart"]["space"]="Richmond";projected.generals["Stuart"]["space"]="Richmond"
    projected.validate()
    check("projectedcapital2SPsoleCavalrygeneralD2under7.44",projected.spaces["Richmond"].infantry["CSA"]==1 and projected.spaces["Richmond"].cavalry==["Stuart"] and projected.spaces["Richmond"].generals==["Stuart"])
    check("projectedManassas7infantry3regularsgeneralSupportlegal",projected.spaces["Manassas"].infantry["CSA"]==7 and projected.spaces["Manassas"].cavalry==[] and len(projected.spaces["Manassas"].generals)==3<=7+1)
    check("current11SPUnionArmycannotcontinueover7SPonordinarywin",b.spaces["Washington, DC"].infantry["USA"]==11 and 11<2*7)
    check("actualStuartdeparturelosesManassasinterceptioncavalrymodifier",b.generals["Bragg"]["defense"]==0 and b.generals["Bragg"]["political"]==max(b.generals[g]["political"] for g in projected.spaces["Manassas"].generals) and [d for d in range(1,7) if d-2<=0]==[1,2] and not [d for d in range(1,7) if d<=0])
    check("nohypotheticalextraSPfromCavalryrepresentation",projected.total_infantry("USA")==b.total_infantry("USA")==35 and projected.total_infantry("CSA")==b.total_infantry("CSA")==27 and sum(c["sp"] for c in projected.cavalry.values())==sum(c["sp"] for c in b.cavalry.values())==1)
    proof=SupplyResolver(projected,graph,NavalResolver(projected,graph)).loc("CSA","Richmond",excluded_space="Hanover")
    check("positiveactualdefenderLOCwithoutthreatenedHanover",proof.status=="supplied" and "Hanover" not in proof.path)
    threat=("Grafton","Franklin, WV","Strasburg","Culpepper","Gordonsville","Hanover","Richmond")
    check("publicCorpscapability6entrythrustisactualconnectedroute",all(any(other==dest for other,e in graph.structural_neighbors(origin,mode="land",turn=2,ordinary_strategy_round=True)) for origin,dest in zip(threat,threat[1:])) and len(threat)-1==6<=8)
    check("publicpickupoutandbackcanmake6within8notunknownhandclaim",b.spaces["Grafton"].infantry["USA"]==5 and b.spaces["Wheeling"].infantry["USA"]==1 and len(threat)-1+2==8 and b.generals["Buell"]["offense"]==1)
    check("unchangedhostileHanoverapproachrequiresattackerOOS8.3",b.spaces["Hanover"].control=="CSA")
    #Final DRMs only: conditional no-event fights, not operation probabilities.
    tallies=[]
    for strength in (5,6):
        pre=forecast(Battle(strength,1,5,4,resource_or_capital=True,defender_fort=True,attacker_force="corps"))
        post=forecast(Battle(strength,2,1 if strength==5 else 3,6,resource_or_capital=True,defender_fort=True,defender_general=True,attacker_force="corps"))
        check("conditionalcapitalcaptureimproves14to0pairs strength"+str(strength),pre["capture_pairs"]==14 and post["capture_pairs"]==0)
        tallies.append({"attacker_sp":strength,"before":{"final_DRM":[5,4],"capture_pairs":14},"after":{"final_DRM":[1 if strength==5 else 3,6],"capture_pairs":0},"conditions":"Buelloffense1, actualfort/capital, attackthroughunchangedhostileHanover; noevents/interceptions/retreatsresolved"})
    earlier=forecast(Battle(6,6,0,4,attacker_force="corps"))
    check("frozenPass15CorpsillustrationneedsadditionalOOSmodifier",earlier["capture_pairs"]==2)
    plan=prepare_military_move(b,graph,"CSA",50,**payload)
    check("actualpurepreparationacceptsindependentCavalry4MP",plan.kind=="CAVALRY" and plan.infantry==0 and len(plan.steps)==4 and plan.movement_allowance==12 and plan.rail_bonus is True)
    check("purevalidatorandprojectiondidnotpayormutateactualprestate",b.canonical_hash()==before_hash and b.normal_round=={"USA":1,"CSA":0} and b.strategy_round==1 and 50 in b.hands["CSA"])
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"status":"corrected_selected_plan_source_review_only","checks_passed":len(checks),"checks":checks,"public_view_hash":digest(view),"source_prestate_hash":before_hash,"original_proposal_retained":True,"correction_before_any_actual_execution":True,"selected_card":50,"use":"OC","selected_force":"actualStuartCavalryBrigade","route":list(route),"source_edges":list(ids),"actual_preparation":{"movement_allowance":12,"actual_path_cost":4,"rail_bonus":True},"projected_defender_supply":proof.to_dict(),"conditional_only_capital_forecasts":tallies,
         "public_tradeoff":"OriginalJohnston1/2OC/5MPwaslegalbutomittedcheaperStuart1SP/1OC/4MPwithsamecapital2SPandsole-generalD2. StuartleavesManassas7infantryandremovescavalry-assisted2of6interception; actoracceptedthatrealtradeoffratherthaninventing8SPdeparturefloor.",
         "frozenPass15_addendum":"The0/2CorpsStrasburgillustrationtherecorrectedBragg/interceptiononly; withstillCSA-controlledWinchesterapproach8.3adds2tothedefender, sofullspecified0/4gives2of36captures. Army3/2isconditionalonsuppliedapproach(e.g.realArmyconversionwithbudget); earlierretreatcanalsochangeforces. ActualnorthernUSA005routeandreceiptareunaffected. Frozenfilesunchanged.","actual_payment_or_movement_certified":False,"completed_games":0,"source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/combat.py","src/simulation/military.py","src/simulation/graph.py","src/simulation/supply.py","docs/DESIGN_SPECIFICATION.md","docs/FORCE_PROCEDURE.md","research/rules_2024_layout.txt","evidence/pass13/operator_pilot/CSA_005.json","evidence/pass13/operator_pilot/CSA_005_before_stuart_review.json","evidence/pass13/operator_pilot/private_after_024.json")},"limits":["Nopaymentmovementresponseorbattleexecutedbythisreview","CounterfactualCRTpairsonly; actualinterceptioneventsorcontrolchangesmayalterboththreatanddefense","Defense0pairsforthisspecifiedbattleisnotpermanentcapitalinvulnerability","Manualplanned-choicecorrectionbeforeexecutionisnotperfectoriginaloperatorreasoningorawinratesample"]}
    (ROOT/"evidence/pass16/operator_review_CSA005_preplan.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"checks_passed":len(checks),"selected_card":50,"route_MP":4,"actual_move_or_payment_certified":False,"completed_games":0}))


if __name__=="__main__":main()
