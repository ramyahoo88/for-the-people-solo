"""Actual27: one5.65 general-only reorganization and one same-card replay.

Only immutable026/027 and journal27 are read. Pending decisions and live views
are deliberately outside this audit. Frozen earlier review files stay intact.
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
    b=WorldState.from_dict(json.loads((folder/"private_after_026.json").read_text()));prepare_normal_dispatch(b)
    a=WorldState.from_dict(json.loads((folder/"private_after_027.json").read_text()))
    history=json.loads((folder/"journal.json").read_text());row=next(r for r in history["records"] if r["index"]==27)
    choice=row["choice"];receipt=row["receipt"];view=policy_view(b,"CSA");checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("exactimmutableactualbeforeafterhashes",b.canonical_hash()==row["before_state"] and a.canonical_hash()==row["after_state"])
    check("exactactualownpublicselectionhash",digest(view)==choice["public_view_hash"])
    check("noopponentidentitiesorRNGinowninput",view["opponent_card_count"]==3 and not any(k in view for k in ("opponent_hand","hands","deck","seed","dice_rng_state","general_rng_state")))
    check("actual5.65reorganizationratherthanCorpsactivation",choice["kind"]=="reorganization" and choice["card_number"]==63 and choice["use"]=="OC" and receipt["action_id"]=="general-reorganization" and "5.65" in receipt["rule_sections"])
    check("oneactuallyheld63paidanddiscardedonce",63 in b.hands["CSA"] and a.hands["CSA"]==[n for n in b.hands["CSA"] if n!=63] and a.deck.discard==b.deck.discard+[63])
    cards={c["number"]:c for c in json.loads((ROOT/"data/module_cards.json").read_text())}
    check("anyOCpermittedactual2islowestremaining",cards[63]["ops"]==min(cards[n]["ops"] for n in b.hands["CSA"])==2 and cards[63]["event_side"]=="USA")
    check("enemy63eventnotfiredbynormalOC",a.blockade==b.blockade and a.event_flags==b.event_flags and a.sw==b.sw and receipt["details"]["sw_transactions"]==[])
    check("opponenthandunchangednoextradrawshuffleorremoval",a.hands["USA"]==b.hands["USA"] and len(a.hands["USA"])==len(a.hands["CSA"])==3 and a.deck.draw_pile==b.deck.draw_pile and len(a.deck.draw_pile)==112 and a.deck.draws==b.deck.draws and a.deck.removed==b.deck.removed and a.deck.rng_state==b.deck.rng_state and a.deck.shuffle_count==b.deck.shuffle_count and a.deck.resolving==[])
    check("oneactualnormalplayproperalternation",b.normal_round=={"USA":2,"CSA":1} and a.normal_round=={"USA":2,"CSA":2} and b.strategy_round==3 and a.strategy_round==4 and a.current_side=="USA" and a.phase=="strategy")
    check("noDispatchorbattlegeneraldicerandomstep",digest(b.dispatch_state)==digest(a.dispatch_state) and b.dice_rng_state==a.dice_rng_state and b.general_rng_state==a.general_rng_state)
    route=("Winchester, VA","Strasburg","Culpepper","Wilderness","Manassas");ids=("east:0092","east:0094","east:0105","east:0106")
    transfer={"general":"J. Johnston","route":list(route),"edge_ids":list(ids),"mode":"road"}
    check("exactselectedandactualsingleJohnstontransfer",choice["payload"]["transfers"]==[transfer] and receipt["details"]["transfers"]==[transfer])
    check("actualrevealedregularsourcegeneralandnoArmyrestriction",b.generals["J. Johnston"]["side"]=="CSA" and b.generals["J. Johnston"]["status"]=="map" and not b.generals["J. Johnston"]["cavalry"] and b.generals["J. Johnston"]["space"]==route[0] and b.spaces[route[0]].army is None)
    graph=MapGraph.load()
    for origin,destination,ident in zip(route,route[1:],ids):
        check("actualavailableallroadedge "+origin+" to "+destination,any(other==destination and e["source_record_id"]==ident and "road" in e["modes"] for other,e in graph.structural_neighbors(origin,mode="road",turn=2,ordinary_strategy_round=True)))
    check("legal4of10roadbudgetnotmixedrailshortcut",len(route)-1==4<=10 and all(b.spaces[n].control=="CSA" and not b.spaces[n].infantry["USA"] and b.spaces[n].fort!="USA" for n in route))
    check("noresponseorinterceptionrollforlonegeneral5.66",len(receipt["details"]["transfers"])==1 and all(s.infantry==a.spaces[n].infantry for n,s in b.spaces.items()) and b.dice_rng_state==a.dice_rng_state)
    exact=True
    for n,s in b.spaces.items():
        expected=asdict(s)
        if n==route[0]:expected["generals"].remove("J. Johnston")
        if n==route[-1]:expected["generals"].append("J. Johnston")
        exact &= expected==asdict(a.spaces[n])
    check("exactonlygeneralrosterchangesallSPPCfortsunchanged",exact)
    check("onlyJohnstongeneralspacefieldchanges",a.generals["J. Johnston"]==b.generals["J. Johnston"]|{"space":"Manassas"} and all(a.generals[n]==g for n,g in b.generals.items() if n!="J. Johnston"))
    check("sourceoneinfantryretainednogeneralstranded",a.spaces["Winchester, VA"].infantry["CSA"]==b.spaces["Winchester, VA"].infantry["CSA"]==1 and a.spaces["Winchester, VA"].generals==[])
    check("Manassas7infantryfourregulargeneralslegal",a.spaces["Manassas"].infantry["CSA"]==7 and len(a.spaces["Manassas"].generals)==4<=7+1 and a.spaces["Manassas"].army is None and a.spaces["Manassas"].cavalry==[])
    high=max(a.generals[g]["political"] for g in a.spaces["Manassas"].generals)
    tied=[g for g in a.spaces["Manassas"].generals if a.generals[g]["political"]==high]
    check("inactiveP8tiepermitsJohnstonD2ratherthanBraggD0",high==8 and set(tied)=={"J. Johnston","Bragg"} and a.generals["J. Johnston"]["defense"]==2 and a.generals["Bragg"]["defense"]==0)
    check("nobonusArmyappointmentrelieforcombinedCorpsratings",b.armies==a.armies and receipt["details"]["sw_transactions"]==[] and a.spaces["Manassas"].army is None)
    check("RichmondStuartandcapitaldefenseuntouched",asdict(a.spaces["Richmond"])==asdict(b.spaces["Richmond"]) and a.cavalry==b.cavalry and a.generals["Stuart"]==b.generals["Stuart"])
    check("actualinfantryandcavalrytotalsconserved",a.total_infantry("USA")==b.total_infantry("USA")==35 and a.total_infantry("CSA")==b.total_infantry("CSA")==27 and sum(c["sp"] for c in a.cavalry.values() if c["side"]=="CSA")==1)
    check("noSWcapitalstatefortresourcechange",a.sw==b.sw=={"USA":{"value":103,"direction":"+"},"CSA":{"value":103,"direction":"+"}} and a.capitals==b.capitals and a.state_control==b.state_control and a.available_forts==b.available_forts and a.destroyed_resources==b.destroyed_resources and a.fort_return_track==b.fort_return_track)
    supply=SupplyResolver(a,graph,NavalResolver(a,graph));proofs={n:supply.loc("CSA",n).to_dict() for n in ("Winchester, VA","Manassas")}
    check("bothactualsourceendpointremainpositivelysupplied",all(p["status"]=="supplied" for p in proofs.values()))
    check("RichmondstalegoalreassessedbeforefreshManassasgoal",b.objectives["CSA"]=={"target":"Richmond","plays_remaining":1} and choice["objective_reassessment"]["previous_target"]=="Richmond" and choice["objective"]=="Manassas" and a.objectives["CSA"]=={"target":"Manassas","plays_remaining":1})
    check("previousRichmondTTLnotreusedandnoopponentclocktick",a.objectives["USA"]==b.objectives["USA"]=={"target":None,"plays_remaining":0} and a.normal_round["CSA"]==b.normal_round["CSA"]+1)
    replay=b.clone();result=apply_choice(replay,graph,choice,"play")
    check("isolatedsamechoiceexactreceipt",result==receipt)
    check("isolatedsamechoiceexactactualafterstate",replay.canonical_hash()==row["after_state"])
    check("immutablebeforeworldunchangedbyreplay",b.canonical_hash()==row["before_state"])
    check("twelvehistoricalnormalplaysnotreplayasnewgame",sum("card_number" in r["choice"] for r in history["records"] if r["index"]<=27)==12)
    a.validate();check("actualstatecardphysicalinvariants",True)
    check("nocompleteSummerturnscenarioorCampaign",a.turn==2 and not a.game_over and a.result is None)
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"pilot_seed":history["seed"],"accepted_actual_index":27,"choice":"CSA_006","checks_passed":len(checks),"checks":checks,"public_view_hash":digest(view),"before_state":b.canonical_hash(),"after_state":a.canonical_hash(),"actual_general_transfer":transfer,"inactive_command":{"eligible_highest_political":tied,"political":8,"intended_legal_tie_choice":"J. Johnston","defense":2,"rating_not_yet_used_in_battle":True},"actual_positive_supply":proofs,"observed_bot_memory":{"before":b.objectives,"after":a.objectives},"paper_memory_note":"AchievedRichmonddeliverywasexplicitlyreassessedandabandoned; newManassasdeliverystarts2andticks1. SinceJohnstonarrived, theknownrunnerfalse-preactionflagagainleavesachievedgoalpending; nextfreshCSAdecisionmustclearitwithoutanothercardortick.","physical_result":{"USA_infantry":35,"CSA_infantry":27,"CSA_cavalry_SP":1,"Winchester_infantry":1,"Manassas_infantry":7,"Manassas_regular_generals":4,"SW":a.sw},"isolated_same_card_replays":1,"new_game_samples_from_replay":0,"historical_normal_plays":12,"Summer_normal_plays":{"USA":2,"CSA":2},"completed_games":0,"hand_identities_written":False,
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/reorganization.py","src/simulation/response_policy.py","scripts/run_operator_pilot.py","docs/FORCE_PROCEDURE.md","docs/DESIGN_SPECIFICATION.md","research/rules_2024_layout.txt","evidence/pass13/operator_pilot/CSA_006.json","evidence/pass13/operator_pilot/private_after_026.json","evidence/pass13/operator_pilot/private_after_027.json")},"limits":["Onegeneral-onlyreorganizationnotSPactivationorautomaticArmycommandpromotion","TiedinactiveCorpscommandchoiceislegal; nobattle/interceptionhasuseditsratingyet","Knownpostreceiptobjectiveclearinggapremainsvisible; norewriteofactual27","Nocurrentviewfuturechoiceornewseedused; isolatedreplayissameactualcard"]}
    (ROOT/"evidence/pass16/operator_review_CSA006_actual.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"checks_passed":len(checks),"exact_isolated_replay":True,"generals_moved":1,"SP_moved":0,"historical_normal_plays":12,"completed_games":0}))


if __name__=="__main__":main()
