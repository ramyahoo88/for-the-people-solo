"""Independent accounting/source checks for the first actual operator play.

The operator made its decision from its public snapshot. After execution the
auditor can read replay state, but emits no opposing hand/future RNG to either
actor. The reconstructed public snapshot must match the original supplied hash.
"""
from pathlib import Path
import hashlib
import json
import sys
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import policy_view
from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.supply import SupplyResolver
from src.combat import Battle,forecast,resolve_roll

PILOT=ROOT/"evidence/pass13/operator_pilot"


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def main():
    choice=json.loads((PILOT/"USA_001.json").read_text())
    journal=json.loads((PILOT/"journal.json").read_text())
    record=journal["records"][0]
    after=WorldState.from_dict(json.loads((PILOT/"private_after_001.json").read_text()))
    #Reverse only the observed operation's public effects to recover the exact
    #pre-decision policy input. Future RNG is neither reversed nor emitted.
    before=after.clone()
    before.spaces["Forts St. Philip/Jackson"].infantry["USA"]=0
    before.spaces["Forts St. Philip/Jackson"].generals.remove("Fremont")
    before.spaces["St. Louis"].infantry["USA"]=2
    before.spaces["St. Louis"].generals.append("Fremont")
    before.generals["Fremont"]["space"]="St. Louis"
    before.deck.discard.remove(58)
    before.hands["USA"][:]=[35,66,64,58]
    before.normal_round["USA"]=0
    before.strategy_round=0
    before.current_side="USA"
    before.objectives["USA"]={"target":None,"plays_remaining":0}
    view=policy_view(before,"USA")
    checks=[]
    def check(name,result):
        assert result,name
        checks.append(name)
    check("public input recovered at exact original actor hash",digest(view)==choice["public_view_hash"]=="ff4dbf8182f2a341188d3c419d751f7ea3ec13937eb6d1de2ecd97a857bf5d72")
    check("snapshot has no seed/future RNG/opposing hand identities",not any(k in view for k in ("seed","dice_rng_state","general_rng_state","deck","opponent_hand")))
    check("actual own hand and public opponent count",view["own_hand"]==[35,66,64,58] and view["opponent_card_count"]==4)
    check("real Dispatch NAVAL purpose first",view["face_up_dispatch"]["id"]=="USA-18" and view["face_up_dispatch"]["purposes"][0]=="NAVAL")
    check("selected real event and actor",choice["side"]=="USA" and choice["card_number"]==58 and choice["use"]=="EC")
    payload=choice["payload"]
    check("selected actual formation and legal event cap",payload["origin"]=="St. Louis" and payload["infantry"]==2 and payload["general"]=="Fremont" and not payload["cavalry"])
    check("source general carried instead of left unsupported",view["spaces"]["St. Louis"]["infantry"]["USA"]==2 and view["spaces"]["St. Louis"]["generals"]==["Fremont"])
    graph=MapGraph.load()
    route=NavalResolver(before,graph).assess_route("USA",payload["origin"],payload["destination"],path=payload["path"],allow_run_guns=True)
    check("actual displayed water route allowed",route.status=="allowed" and list(route.path)==payload["path"])
    check("exactly one actual noncoastal fort requires guns",tuple(route.running_guns)==("Columbus, KY",))
    check("actual source has positive LOC",SupplyResolver(before,graph,NavalResolver(before,graph)).loc("USA","St. Louis").status=="supplied")
    faces=[d for d in range(1,7) if d+2>=4]
    check("Porter guns success is five raw faces",faces==[2,3,4,5,6])
    b=Battle(2,0,4,0,defender_fort=True,naval=True,attacker_force="corps")
    f=forecast(b)
    check("conditional emptyfort capture and surviving force all36",f["capture_pairs"]==36 and f["attacker_alive_pairs"]==36)
    counter=forecast(Battle(2,1,2,0,resource_or_capital=True,defender_general=True,naval=True,attacker_force="corps"))
    check("rejected Memphis corrected no2to1bonus has5of36",counter["capture_pairs"]==5)
    counter2=forecast(Battle(2,1,2,0,resource_or_capital=True,naval=True,attacker_force="corps"))
    check("rejected LittleRock corrected has5of36",counter2["capture_pairs"]==5)
    receipt=record["receipt"]["details"]
    check("one actual successful guns roll",receipt["rolls"]==[{"purpose":"running_guns","space":"Columbus, KY","die":4,"modifier":2,"succeeded":True}])
    battle=next(x["details"] for x in receipt["entries"] if x["kind"]=="amphibious_battle")
    check("real recorded inputs are conditional4and0",battle["inputs"]["attacker_drm"]==4 and battle["inputs"]["defender_drm"]==0 and battle["inputs"]["attacker_sp"]==2 and battle["inputs"]["defender_sp"]==0)
    r=resolve_roll(b,4,4)
    check("actual recorded battle dice and CRT independently recompute",battle["outcome"]==r)
    check("exact actual casualty no waived automaticwin",battle["casualties"]["USA"]["infantry_losses"]==1 and r["attacker_sp_before_retreat"]==1)
    check("no generalcasualty roll at modified8and4",len(battle["rolls"])==1 and not r["possible_general_casualty_window"])
    check("surviving endpoint and actual general",after.spaces[payload["destination"]].infantry["USA"]==1 and after.generals["Fremont"]["space"]==payload["destination"])
    check("departure exact source emptied",after.spaces["St. Louis"].infantry["USA"]==0 and after.spaces["St. Louis"].generals==[])
    check("wholecountry infantry loss only actual casualty",before.total_infantry("USA")==19 and after.total_infantry("USA")==18 and before.total_infantry("CSA")==after.total_infantry("CSA")==13)
    check("political control unchanged by occupation",after.spaces[payload["destination"]].control=="CSA" and after.spaces[payload["destination"]].pc is None)
    check("Washington Army untouched",after.spaces["Washington, DC"].infantry["USA"]==5 and after.spaces["Washington, DC"].army=="Army of the Potomac")
    check("SW and naval tracks unchanged",after.sw==before.sw and after.blockade==0 and after.amphibious==0)
    check("one actual card consumed with no replacement",after.hands["USA"]==[35,66,64] and len(after.hands["CSA"])==4 and len(after.deck.draw_pile)==122 and after.deck.discard==[58] and not after.deck.removed)
    check("one normalplay then opposing round",after.normal_round=={"USA":1,"CSA":0} and after.strategy_round==1 and after.current_side=="CSA" and after.phase=="strategy")
    check("inclusive objective remains only one normalplay",after.objectives["USA"]=={"target":payload["destination"],"plays_remaining":1})
    check("no fullgame flag",not after.game_over and journal["complete_games"]==0 and journal["automated_games"]==0)
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"accepted_actual_play":"USA_001","checks_passed":len(checks),"checks":checks,
         "public_view_hash":digest(view),"actual_outcome":{"guns":"4+2 succeeds","battle_dice":[4,4],"union_infantry":18,"confederate_infantry":13,"destination_infantry":1,"sw":after.sw,"completed_games":0},
         "policy_review_limit":"Original rejectedcounterfactualratio and Memphis theatrelabel required explanationcorrections. Selected action legal; fulltargetshortlistoptimality/normalpolicyselection remains manuallyaudited, not autonomous candidateenumeration.",
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/combat.py","src/simulation/battle.py","src/simulation/naval.py","src/simulation/naval_actions.py","src/simulation/supply.py","evidence/pass13/operator_pilot/USA_001.json","evidence/pass13/operator_pilot/USA_001_before_ratio_correction.json","evidence/pass13/operator_pilot/private_after_001.json")},
         "limits":["Oneoperator-selectedplay,not a fullturn/scenario/game","Actual private replay data used only afterdecision for accounting; no opposinghand/futuredie input supplied toactors","Original policyview reconstructed exactly by its hash; full privateprestate/RNGnotreconstructed"]}
    (ROOT/"evidence/pass13/operator_review_USA_001.json").write_text(json.dumps(out,indent=2)+"\n")
    (ROOT/"evidence/pass13/operator_review_USA_001_public_before.json").write_text(json.dumps({"public_view_hash":digest(view),"view":view,"provenance":"reconstructed publicinput; exacthashmatches originalactor choice"},indent=2)+"\n")
    print(json.dumps({"checks_passed":len(checks),"accepted_actual_play":"USA_001","completed_games":0}))


if __name__=="__main__":
    main()
