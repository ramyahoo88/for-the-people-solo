"""Independent immutable actual25 audit and one isolated same-card replay.

Frozen pre-plan evidence is not rewritten. Only after024/025 and journal25 are
used; the mutable current view and the pending Union decision are not read.
"""
from pathlib import Path
from dataclasses import asdict
from datetime import datetime,timezone
import hashlib,json,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import prepare_normal_dispatch,policy_view
from src.simulation.graph import MapGraph
from src.simulation.supply import SupplyResolver
from src.simulation.naval import NavalResolver
from scripts.run_operator_pilot import apply_choice


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def main():
    folder=ROOT/"evidence/pass13/operator_pilot"
    b=WorldState.from_dict(json.loads((folder/"private_after_024.json").read_text()));prepare_normal_dispatch(b)
    a=WorldState.from_dict(json.loads((folder/"private_after_025.json").read_text()))
    history=json.loads((folder/"journal.json").read_text());row=next(r for r in history["records"] if r["index"]==25)
    choice=row["choice"];detail=row["receipt"]["details"];view=policy_view(b,"CSA")
    original=json.loads((folder/"CSA_005_before_stuart_review.json").read_text())
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("exact immutable actualbeforeafter hashes",b.canonical_hash()==row["before_state"] and a.canonical_hash()==row["after_state"])
    check("exact originalownpublic selectionhash",digest(view)==choice["public_view_hash"]==original["public_view_hash"])
    check("owninputnoopponenthandorRNG",view["opponent_card_count"]==4 and not any(k in view for k in ("opponent_hand","seed","deck","dice_rng_state","general_rng_state")))
    check("acceptedcorrected50Stuartnotoriginal63Johnston",choice["card_number"]==50 and choice["use"]=="OC" and choice["payload"]["commander"]=="Stuart" and original["card_number"]==63 and original["payload"]["commander"]=="J. Johnston")
    check("actualoneheld50OCpaidanddiscardedonce",50 in b.hands["CSA"] and a.hands["CSA"]==[c for c in b.hands["CSA"] if c!=50] and a.deck.discard==b.deck.discard+[50])
    check("opponenthandunchangedandnoextradraworremoval",a.hands["USA"]==b.hands["USA"] and len(a.hands["USA"])==len(a.hands["CSA"])==4 and a.deck.draw_pile==b.deck.draw_pile and len(a.deck.draw_pile)==112 and a.deck.draws==b.deck.draws and a.deck.removed==b.deck.removed and a.deck.rng_state==b.deck.rng_state and a.deck.shuffle_count==b.deck.shuffle_count and a.deck.resolving==[])
    check("actualoneCSAnormalturnnextUSA",b.normal_round=={"USA":1,"CSA":0} and a.normal_round=={"USA":1,"CSA":1} and b.strategy_round==1 and a.strategy_round==2 and a.current_side=="USA" and a.phase=="strategy")
    check("noextramoveorresponseDispatch",digest(b.dispatch_state)==digest(a.dispatch_state))
    check("noBattleGeneralorDeckRNGstep",b.dice_rng_state==a.dice_rng_state and b.general_rng_state==a.general_rng_state and b.deck.rng_state==a.deck.rng_state)
    check("actualCavalrymovementoneindivisiblebrigade",detail["plan"]["kind"]=="CAVALRY" and detail["plan"]["infantry"]==0 and detail["plan"]["cavalry"]==["Stuart"] and detail["plan"]["generals"]==["Stuart"] and detail["formation"]["infantry"]==0 and detail["formation"]["cavalry"]==["Stuart"])
    route=("Manassas","Culpepper","Gordonsville","Hanover","Richmond");ids=("east:0022","east:0023","east:0039","east:0036")
    check("exactactual4stepfriendlyrailroute",tuple(s["space"] for s in detail["steps_executed"])==route[1:] and tuple(s["edge_id"] for s in detail["plan"]["steps"])==ids and all(s["mode"]=="rail" for s in detail["plan"]["steps"]))
    graph=MapGraph.load()
    for origin,destination,ident in zip(route,route[1:],ids):
        check("actualavailable sourceedge "+origin+" to "+destination,any(other==destination and e["source_record_id"]==ident and "rail" in e["modes"] for other,e in graph.structural_neighbors(origin,mode="land",turn=2,ordinary_strategy_round=True)))
    check("actuallegal4MPwithallfriendlyrailbonus12",detail["movement_spent"]==4 and detail["movement_allowance"]==12 and detail["plan"]["rail_bonus"] is True and detail["stopped"] is None and detail["endpoint"]=="Richmond")
    check("noactualpickupdroporconversion",all(s["action"]=="move" and not any(s[k] for k in ("pickup_infantry","drop_infantry","pickup_generals","drop_generals","pickup_cavalry","drop_cavalry")) for s in detail["plan"]["steps"]))
    check("all9actualresponsewindowsimplemented",[e["window"] for e in detail["entries"]]==["activation"]+[w for _ in range(4) for w in ("before_expenditure","entry")] and all(e["details"]["implemented"] is True and not e["details"]["decisions"] for e in detail["entries"]))
    check("actualnointerception battle crossingroll orSW",all(e["kind"]=="response" for e in detail["entries"]) and detail["sw_transactions"]==[] and detail["crossing_checks"]==[])
    exact=True
    for n,s in b.spaces.items():
        expected=asdict(s)
        if n=="Manassas":expected["generals"].remove("Stuart");expected["cavalry"].remove("Stuart")
        if n=="Richmond":expected["generals"].append("Stuart");expected["cavalry"].append("Stuart")
        exact &= expected==asdict(a.spaces[n])
    check("onlyactualbrigadeandgeneralrelocateallinfantryPCunchanged",exact)
    check("StuartlinkedgeneralSPremainsoneunit",a.cavalry=={**b.cavalry,"Stuart":{**b.cavalry["Stuart"],"space":"Richmond"}} and a.generals["Stuart"]==b.generals["Stuart"]|{"space":"Richmond"} and all(a.generals[n]==g for n,g in b.generals.items() if n!="Stuart"))
    check("noadditionalSPorloss USA35CSA27plus1cavalry",a.total_infantry("USA")==b.total_infantry("USA")==35 and a.total_infantry("CSA")==b.total_infantry("CSA")==27 and sum(c["sp"] for c in a.cavalry.values() if c["side"]=="CSA")==1)
    check("actualManassas7infantry3regulargenerals",a.spaces["Manassas"].infantry["CSA"]==7 and a.spaces["Manassas"].cavalry==[] and len(a.spaces["Manassas"].generals)==3 and 3<=7+1)
    check("actualRichmond1inf1cavalrysoleStuartnoArmy",a.spaces["Richmond"].infantry["CSA"]==1 and a.spaces["Richmond"].cavalry==["Stuart"] and a.spaces["Richmond"].generals==["Stuart"] and a.spaces["Richmond"].army is None and a.spaces["Richmond"].fort=="CSA")
    check("originalJohnstonandWinchesterinfantrydidnotmove",a.generals["J. Johnston"]==b.generals["J. Johnston"] and a.spaces["Winchester, VA"].infantry["CSA"]==b.spaces["Winchester, VA"].infantry["CSA"]==1)
    check("noArmycommandorotherphysicalresourcechange",a.armies==b.armies and a.available_forts==b.available_forts and a.fort_return_track==b.fort_return_track and a.destroyed_resources==b.destroyed_resources and a.capitals==b.capitals and a.state_control==b.state_control and a.event_flags==b.event_flags)
    check("noCSSSumtereventSWortrackeffectfromOC",a.sw==b.sw=={"USA":{"value":103,"direction":"+"},"CSA":{"value":103,"direction":"+"}} and a.blockade==b.blockade and a.amphibious==b.amphibious)
    proof=SupplyResolver(a,graph,NavalResolver(a,graph)).loc("CSA","Richmond",excluded_space="Hanover")
    check("actualpositivecapitalLOCwithoutHanover",proof.status=="supplied" and "Hanover" not in proof.path)
    check("USAobjectiveclocknotadvancedbyenemynormalplay",a.objectives["USA"]==b.objectives["USA"]=={"target":"West Virginia control (4 spaces)","plays_remaining":1})
    check("observedCSAclocktickoncebutachieveddeliverymemoryisstale",b.objectives["CSA"]=={"target":None,"plays_remaining":0} and a.objectives["CSA"]=={"target":"Richmond","plays_remaining":1} and choice["objective_achieved"] is False)
    #Exact isolated replay of this SAME selected card, not the live pilot save.
    replay=b.clone();receipt=apply_choice(replay,graph,choice,"play")
    check("isolatedsamecardreplayexactreceipt",receipt==row["receipt"])
    check("isolatedsamecardreplayexactafterhash",replay.canonical_hash()==row["after_state"])
    check("actualbeforeunchangedbyisolatedreplay",b.canonical_hash()==row["before_state"])
    check("tencumulativeactualnormalplaysnotareplaynewgame",sum("card_number" in r["choice"] for r in history["records"] if r["index"]<=25)==10)
    a.validate();check("allactualcardboardcomponentinvariants",True)
    check("noSummerturnscenarioorCampaigncompletion",a.turn==2 and not a.game_over and a.result is None)
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"pilot_seed":history["seed"],"accepted_actual_index":25,"choice":"CSA_005","checks_passed":len(checks),"checks":checks,"before_state":b.canonical_hash(),"after_state":a.canonical_hash(),"source_corrected_choice_bound":True,"original_Johnston_proposal_retained":True,"actual_response_calls":9,"physical_result":{"USA_infantry":35,"CSA_infantry":27,"CSA_cavalry_SP":1,"Manassas_infantry":7,"Richmond_infantry":1,"Richmond_cavalry_SP":1,"SW":a.sw},"actual_endpoint_supply":proof.to_dict(),"observed_saved_objectives":a.objectives,
         "policy_bookkeeping_findings":[{"kind":"achieved_delivery_objective_stale_after_success","observed":"Richmond/1remaining","reason":"Plannedobjective_achieved:falsewasnotpost-resolvedbyrunner","official_game_resource_error":False,"resolution":"NextfreshCSAactorclearsachievedmemorybeforeprioritiesperpaperwithoutcardactionDispatchortick; donotretconactual25"}],"isolated_same_card_replays_in_this_check":1,"new_games_from_replay":0,"historical_normal_plays":10,"Summer_normal_plays":{"USA":1,"CSA":1},"completed_games":0,"hand_identities_written":False,
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/military.py","src/simulation/response_policy.py","scripts/run_operator_pilot.py","docs/FORCE_PROCEDURE.md","docs/DESIGN_SPECIFICATION.md","evidence/pass13/operator_pilot/CSA_005_before_stuart_review.json","evidence/pass13/operator_pilot/private_after_024.json","evidence/pass13/operator_pilot/private_after_025.json")},"limits":["SingleunopposedCavalrymove; battle/interrupt/casualtybranchesnotexercised","Preexecutionplanned-choicecorrectiondoesnotprovetheoriginalpolicyoperatorenumeratedallcandidates","StaleRichmonddeliverymemoryretainedasobservedpaper-administrationgap; actualworldnotedited","Isolatedreplayisthesameactualcardnotnewgameorwinratesample"]}
    (ROOT/"evidence/pass16/operator_review_CSA005_actual.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"checks_passed":len(checks),"exact_isolated_replay":True,"actual_response_calls":9,"historical_normal_plays":10,"recorded_bookkeeping_gaps":1,"completed_games":0}))


if __name__=="__main__":main()
