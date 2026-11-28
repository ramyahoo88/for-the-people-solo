"""Independent actual paid PC/fort transitions, pilot indices3and4."""
from pathlib import Path
from datetime import datetime,timezone
from dataclasses import asdict
import json,hashlib,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import policy_view,prepare_normal_dispatch
from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.supply import SupplyResolver


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def review(index,side,label):
    folder=ROOT/"evidence/pass13/operator_pilot"
    before=WorldState.from_dict(json.loads((folder/f"private_after_{index-1:03}.json").read_text()))
    prepare_normal_dispatch(before)
    after=WorldState.from_dict(json.loads((folder/f"private_after_{index:03}.json").read_text()))
    choice=json.loads((folder/f"{label}.json").read_text())
    record=next(x for x in json.loads((folder/"journal.json").read_text())["records"] if x["index"]==index)
    view=policy_view(before,side)
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("exact privatebeforematchesjournal",before.canonical_hash()==record["before_state"])
    check("exact publicactorinputmatcheschoice",digest(view)==choice["public_view_hash"])
    check("actorviewhasnootherhandorfutureRNG",not any(k in view for k in ("seed","deck","dice_rng_state","general_rng_state","opponent_hand")))
    check("cardwasactuallyheld",choice["card_number"] in before.hands[side])
    check("printedOCpaymentonly",choice["use"]=="OC")
    check("allinfantryunchanged",before.total_infantry("USA")==after.total_infantry("USA")==18 and before.total_infantry("CSA")==after.total_infantry("CSA")==16)
    check("generalsArmiescavalryandcapitalsunchanged",before.generals==after.generals and before.armies==after.armies and before.cavalry==after.cavalry and before.capitals==after.capitals)
    check("noextracarddraworremoval",len(after.deck.draw_pile)==len(before.deck.draw_pile)==122 and after.deck.removed==before.deck.removed==[])
    check("one actual discardedOC",after.deck.discard==before.deck.discard+[choice["card_number"]])
    check("onlyownhandpaid",after.hands[side]==[n for n in before.hands[side] if n!=choice["card_number"]] and after.hands["CSA" if side=="USA" else "USA"]==before.hands["CSA" if side=="USA" else "USA"])
    check("one normalroundandproperalternation",after.normal_round[side]==before.normal_round[side]+1 and after.strategy_round==before.strategy_round+1 and after.current_side!=(side) and after.phase=="strategy")
    check("noresourceorblockadetrackchange",after.destroyed_resources==before.destroyed_resources and after.blockade==before.blockade and after.amphibious==before.amphibious)
    graph=MapGraph.load()
    naval_before,naval_after=NavalResolver(before,graph),NavalResolver(after,graph)
    checks_details={}
    if side=="USA":
        check("realoneOCtarget",choice["card_number"]==66 and choice["payload"]["targets"]==["Forts St. Philip/Jackson"])
        check("liveobjectiveoneplaybeforethenachieved",before.objectives[side]=={"target":"Forts St. Philip/Jackson","plays_remaining":1} and after.objectives[side]=={"target":None,"plays_remaining":0})
        check("actualfriendlyinfantryatcoastalfort",before.spaces["Forts St. Philip/Jackson"].infantry["USA"]==1 and before.spaces["Forts St. Philip/Jackson"].infantry["CSA"]==0)
        proof=SupplyResolver(before,graph,naval_before).loc("USA","Forts St. Philip/Jackson")
        check("positiveactualLOCnotjustOOSimmunity",proof.status=="supplied" and proof.evidence.get("coastal_OOS_immunity_used_as_LOC") is False)
        check("exactactualcontrolcapture",before.spaces["Forts St. Philip/Jackson"].control=="CSA" and after.spaces["Forts St. Philip/Jackson"].pc=="USA")
        check("onlyfortPCboardfieldchanges",all((asdict(a)|{"pc":"USA"})==asdict(after.spaces[n]) if n=="Forts St. Philip/Jackson" else asdict(a)==asdict(after.spaces[n]) for n,a in before.spaces.items()))
        check("actualfortuneSWarithmetic",before.sw=={"USA":{"value":100,"direction":"-"},"CSA":{"value":100,"direction":"+"}} and after.sw=={"USA":{"value":103,"direction":"+"},"CSA":{"value":96,"direction":"-"}})
        check("noavailablefortcounterchangedforprintedcoastalfort",before.available_forts==after.available_forts and before.fort_return_track==after.fort_return_track)
        check("associatedNOLAblockadeportclosedbyguardPC",after.spaces["New Orleans"].control=="CSA" and after.spaces["New Orleans"].infantry["CSA"]==1 and naval_after.blockade_port_open("New Orleans",lambda *args:True) is False)
        check("actualsouthernMississippipressureopens",naval_before.naval_control("New Orleans") is False and naval_after.naval_control("New Orleans") is True and naval_after.naval_control("Vicksburg") is True)
        check("Doverstilldeniesitsrivers",naval_after.naval_control("Nashville") is False)
        check("ColumbusfortpreventsfullMississippiBonus",naval_after.mississippi_control() is False and not after.mississippi_bonus_awarded)
        check("noWilsonsCreekeventeffect",record["receipt"]["action_id"]=="normal-oc-political-placement" and len(after.deck.discard)==3)
        checks_details["positive_supply"]=proof.to_dict()
    else:
        check("onlyactualthreeOC61canpay",choice["card_number"]==61 and before.hands[side]==[16,98,61])
        cards={c["number"]:c for c in json.loads((ROOT/"data/module_cards.json").read_text())}
        check("61isenemyeventnotfired",cards[61]["ops"]==3 and cards[61]["event_side"]=="USA" and cards[16]["ops"]==cards[98]["ops"]==2)
        check("constructactualfieldfortatcontrolledspace",before.spaces["New Orleans"].control=="CSA" and before.spaces["New Orleans"].fort is None and after.spaces["New Orleans"].fort=="CSA" and not before.spaces["New Orleans"].coastal_fort)
        check("counterconservationthreeavailabletotwo",before.available_forts["CSA"]==3 and after.available_forts["CSA"]==2 and sum(s.fort=="CSA" for s in after.spaces.values())==4)
        check("onlyonefortboardfieldchanges",all((asdict(a)|{"fort":"CSA"})==asdict(after.spaces[n]) if n=="New Orleans" else asdict(a)==asdict(after.spaces[n]) for n,a in before.spaces.items()))
        proof=SupplyResolver(before,graph,naval_before).loc("CSA","New Orleans")
        check("positiveactualconstructionLOC",proof.status=="supplied" and proof.source=="Jackson, MS")
        check("SWunchangedbyconstruction",before.sw==after.sw=={"USA":{"value":103,"direction":"+"},"CSA":{"value":96,"direction":"-"}})
        check("actualgarrisonedcounterfortdeniesportpressure",naval_before.naval_control("New Orleans") is True and naval_after.naval_control("New Orleans") is False)
        check("upstreamVicksburgpressuredeniedagain",naval_after.naval_control("Vicksburg") is False)
        check("coastalPCcaptureisnotreversed",after.spaces["Forts St. Philip/Jackson"].control=="USA")
        check("achievedfortobjectivecleared",after.objectives[side]=={"target":None,"plays_remaining":0})
        check("noShipIslandeventeffect",record["receipt"]["action_id"]=="build-fort-New Orleans" and len(after.deck.discard)==4)
        checks_details["positive_supply"]=proof.to_dict()
    check("noearlycompletegameclaim",not after.game_over)
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"accepted_actual_play":label,
         "checks_passed":len(checks),"checks":checks,"public_view_hash":digest(view),"details":checks_details,
         "completed_games":0,"source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in (
             "src/simulation/military.py","src/simulation/political_action.py","src/simulation/naval.py","src/simulation/supply.py",
             f"evidence/pass13/operator_pilot/{label}.json",f"evidence/pass13/operator_pilot/private_after_{index-1:03}.json",f"evidence/pass13/operator_pilot/private_after_{index:03}.json")},
         "limits":["Oneoperatorselectedpaidplay; wholeturn/scenarioincomplete","Privateauditonlyafterdecision; nohiddenhandorfuturedrawsuppliedtoactors"]}
    (ROOT/f"evidence/pass13/operator_review_{label}.json").write_text(json.dumps(out,indent=2)+"\n")
    (ROOT/f"evidence/pass13/operator_review_{label}_public_before.json").write_text(json.dumps({"public_view_hash":digest(view),"view":view},indent=2)+"\n")
    return {"play":label,"checks_passed":len(checks),"completed_games":0}


if __name__=="__main__":
    print(json.dumps([review(3,"USA","USA_002"),review(4,"CSA","CSA_002")]))
