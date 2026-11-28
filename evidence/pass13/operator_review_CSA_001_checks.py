"""Independent actual-card/port/accounting checks for accepted CSA_001."""
from pathlib import Path
import hashlib
import json
import sys
from dataclasses import asdict
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import prepare_normal_dispatch,policy_view
from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.supply import SupplyResolver


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def main():
    folder=ROOT/"evidence/pass13/operator_pilot"
    choice=json.loads((folder/"CSA_001.json").read_text())
    before=WorldState.from_dict(json.loads((folder/"private_after_001.json").read_text()))
    prepare_normal_dispatch(before)
    after=WorldState.from_dict(json.loads((folder/"private_after_002.json").read_text()))
    records=json.loads((folder/"journal.json").read_text())["records"]
    record=next(x for x in records if x["index"]==2)
    view=policy_view(before,"CSA")
    checks=[]
    def check(name,result):
        assert result,name
        checks.append(name)
    check("exact actorpublic input replayed",digest(view)==choice["public_view_hash"]=="3d5c902f8cef6aa3465bc2412cedb7187646321ceb66a42ce635615fe1ef56b9")
    check("actual beforestate matches journal",before.canonical_hash()==record["before_state"])
    check("snapshot withholds opponent hand/future randomness",not any(k in view for k in ("seed","dice_rng_state","general_rng_state","deck","opponent_hand")))
    check("actual own hand and opposite public count",view["own_hand"]==[17,16,98,61] and view["opponent_card_count"]==3)
    check("current Dispatch COMMAND then SUPPORT",view["face_up_dispatch"]["id"]=="CSA-09" and view["face_up_dispatch"]["purposes"][:2]==["COMMAND","SUPPORT"])
    check("no actual CSA Army and no fiveSPcreation stack",not any(a["side"]=="CSA" for a in before.armies.values()) and max(s.infantry["CSA"]+sum(before.cavalry[c]["side"]=="CSA" for c in s.cavalry) for s in before.spaces.values())==3)
    check("actual printed event payment",choice["side"]=="CSA" and choice["card_number"]==17 and choice["use"]=="EC")
    placements=choice["payload"]["choices"]["placements"]
    wanted={"New Orleans":1,"Mobile":1,"Savannah":1}
    check("three distinct ports exactly oneSPeach",len(placements)==3 and {p["space"]:p["infantry"] for p in placements}==wanted)
    graph=MapGraph.load()
    navy=NavalResolver(before,graph)
    supply=SupplyResolver(before,graph,navy)
    resource_for={"New Orleans":"Jackson, MS","Mobile":"Jackson, MS","Savannah":"Charleston, SC"}
    for port,resource in resource_for.items():
        check(port+" friendlyCSAport",before.spaces[port].control=="CSA" and before.spaces[port].infantry["USA"]==0)
        guard=navy.guards[port]
        check(port+" associatedguardstillCSAcontrolled",before.spaces[guard].control=="CSA")
        proof=supply.loc_to("CSA",port,{resource})
        check(port+" actualLOCtoanotherundestroyedresource",proof.status=="supplied" and proof.source==resource and not before.spaces[resource].resource_destroyed and before.spaces[resource].resource_value>0)
        check(port+" actual10.52openport",navy.blockade_port_open(port,lambda work,name,excluded,res=resource:supply.loc_to("CSA",name,{res}).status=="supplied") is True)
        check(port+" actualoneSPincrement",after.spaces[port].infantry["CSA"]==before.spaces[port].infantry["CSA"]+1)
    changed=[]
    for name in before.spaces:
        a,b=asdict(before.spaces[name]),asdict(after.spaces[name])
        if a!=b:
            changed.append(name)
            a["infantry"]["CSA"]+=1
            check(name+" changedonlyprintedinfantry",a==b)
    check("no unlisted board change",set(changed)==set(wanted))
    check("actualSPtotals18USA16CSA",before.total_infantry("USA")==after.total_infantry("USA")==18 and before.total_infantry("CSA")==13 and after.total_infantry("CSA")==16)
    check("no generalArmycavalryfortcapitalmovement",before.generals==after.generals and before.armies==after.armies and before.cavalry==after.cavalry and before.capitals==after.capitals and before.available_forts==after.available_forts)
    check("no SWortrackeffect",before.sw==after.sw and before.blockade==after.blockade and before.amphibious==after.amphibious)
    check("oneprintedcarddiscardnoextra draw",after.deck.discard==[58,17] and not after.deck.removed and len(after.deck.draw_pile)==122 and after.hands["CSA"]==[16,98,61] and len(after.hands["USA"])==3)
    check("oneCSA normalplaynextUSA",after.normal_round=={"USA":1,"CSA":1} and after.strategy_round==2 and after.current_side=="USA" and after.phase=="strategy")
    check("no sourceclaimcompletegame",not after.game_over)
    #Reinforcement can target a later public threat. Current direct naval
    #movement from occupied-but-CSA-controlled guard is already correctly denied.
    denied=navy.assess_route("USA","Forts St. Philip/Jackson","New Orleans")
    check("occupiedhostileguardnotyetlegalUnionnavalorigin",denied.status=="blocked")
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"accepted_actual_play":"CSA_001","checks_passed":len(checks),"checks":checks,
         "public_view_hash":digest(view),"actual_outcome":{"placements":wanted,"union_infantry":18,"confederate_infantry":16,"draw_count":122,"discard":[58,17],"completed_games":0},
         "policy_note":"Selectedevent/portplacementslegalandconsistentwithSUPPORTafterunavailableArmycreation. DirectFremontnavalthreatrequirescoastalPCconversionfirst; reinforcementcanaddressalaterpublicthreat.",
         "rejected_hypothesis":"AuditorinitiallywonderedwhetherFortPJtoNOLAnavalguardwasmissing. Actualprobeshowsgenericfriendly-origincheckalreadyblocks; noenginebugattributed.",
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/naval.py","src/simulation/board_events.py","src/simulation/supply.py","evidence/pass13/operator_pilot/CSA_001.json","evidence/pass13/operator_pilot/private_after_001.json","evidence/pass13/operator_pilot/private_after_002.json")},
         "limits":["Oneactualoperatorplay,notfullturn/game","Privateauditstateusedafterdecision; noopposinghandorfutureRNGsuppliedtoactors","Thisdoesnotcertifyfullautonomouscandidategenerationorstrength"]}
    (ROOT/"evidence/pass13/operator_review_CSA_001.json").write_text(json.dumps(out,indent=2)+"\n")
    (ROOT/"evidence/pass13/operator_review_CSA_001_public_before.json").write_text(json.dumps({"public_view_hash":digest(view),"view":view,"provenance":"exactpublicinputreplayedfromprioractualpoststateandnormalDispatchreveal"},indent=2)+"\n")
    print(json.dumps({"checks_passed":len(checks),"accepted_actual_play":"CSA_001","completed_games":0}))


if __name__=="__main__":
    main()
