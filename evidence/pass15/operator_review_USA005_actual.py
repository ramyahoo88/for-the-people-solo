"""Independent exact actual84 Campaign audit and one isolated recorded replay.

No request is sent to an actor and the live pilot save is never mutated. The
three retained own-public requests are checked against hand-built intermediate
positions, actual component prefixes and the separately retained decisions.
"""
from pathlib import Path
from dataclasses import asdict
from datetime import datetime,timezone
from collections import Counter
from copy import deepcopy
import hashlib,json,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState
from src.simulation.controller import prepare_normal_dispatch,policy_view
from src.simulation.graph import MapGraph
from src.simulation.naval import NavalResolver
from src.simulation.supply import SupplyResolver
from scripts.run_operator_pilot import apply_choice
from scripts.operator_campaign_choices import RecordedCampaignChoices


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def main():
    folder=ROOT/"evidence/pass13/operator_pilot";episode=folder/"campaign_024"
    b=WorldState.from_dict(json.loads((folder/"private_after_023.json").read_text()));prepare_normal_dispatch(b)
    a=WorldState.from_dict(json.loads((folder/"private_after_024.json").read_text()))
    history=json.loads((folder/"journal.json").read_text())
    row=next(r for r in history["records"] if r["index"]==24)
    outer=row["receipt"]["details"];ledger=outer["campaign_ledger"];choice=row["choice"]
    requests=[json.loads((episode/f"public_request_{i:02}.json").read_text()) for i in (1,2,3)]
    decisions=[json.loads((episode/f"decision_{i:02}.json").read_text()) for i in (1,2,3)]
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    check("exactactual pre andpost journal hashes",b.canonical_hash()==row["before_state"] and a.canonical_hash()==row["after_state"])
    check("original ownpublic snapshot matchesouterchoice",digest(policy_view(b,"USA"))==choice["public_view_hash"])
    halt=json.loads((folder/"halt_024.json").read_text())
    check("originalroutinghalt substantivechoiceunchanged",halt["before_state"]==row["before_state"] and all(halt["choice"][k]==choice[k] for k in ("card_number","use","payload","target","objective")))
    check("threeactualper-slotchoices retainedinouterjournal",row["campaign_decisions"]==decisions==json.loads((episode/"decisions.json").read_text()))
    check("actualoneheld84EC paymentnotOC",choice["card_number"]==84 and choice["use"]=="EC" and 84 in b.hands["USA"] and a.hands["USA"]==[c for c in b.hands["USA"] if c!=84])
    check("exactsoleoutercarddiscardedotherhandunchanged",a.deck.discard==b.deck.discard+[84] and a.hands["CSA"]==b.hands["CSA"] and len(a.hands["USA"])==4 and len(a.hands["CSA"])==5)
    check("no extraStrategydrawremovalreshuffle",a.deck.draw_pile==b.deck.draw_pile and len(a.deck.draw_pile)==112 and a.deck.removed==b.deck.removed and a.deck.draws==b.deck.draws and a.deck.shuffle_count==b.deck.shuffle_count and a.deck.rng_state==b.deck.rng_state and a.deck.resolving==[])
    check("exactonewhole normalplaynot3",b.normal_round=={"USA":0,"CSA":0} and a.normal_round=={"USA":1,"CSA":0} and b.strategy_round==0 and a.strategy_round==1 and a.current_side=="CSA" and a.phase=="strategy")
    check("outerobjectiveclockcountsoneonly",b.objectives["USA"]=={"target":None,"plays_remaining":0} and a.objectives["USA"]=={"target":"West Virginia control (4 spaces)","plays_remaining":1})
    check("noextracampaignDispatchorreactionDispatch",digest(b.dispatch_state)==digest(a.dispatch_state))
    check("noactualbattlegunsorarrivalRNGconsumed",a.dice_rng_state==b.dice_rng_state and a.general_rng_state==b.general_rng_state)
    check("actual3slots1navalnospecialArmyexception",ledger["maximum"]==ledger["slots_used"]==3 and ledger["naval_moves"]==1 and ledger["special_army_naval"] is False and len(ledger["activations"])==3)
    check("actualreleasedthreeadaptersnotordinaryeventshortcut",[r["adapter"] for r in outer["activations"]]==["MILITARY","NAVAL","DIVISION"] and [r["receipt"]["action_id"] for r in outer["activations"]]==["land-corps-Washington, DC-Grafton","naval-Cairo-Parkersburg","land-division-Harpers Ferry-Washington, DC"])
    used=ledger["used_components"];tokens=[c for c in used if c.startswith("infantry:")]
    check("exact9distinctinfantry2generalsnoArmycomponent",len(used)==len(set(used))==11 and len(tokens)==9 and {c for c in used if c.startswith("general:")}=={"general:Burnside","general:Buell"} and not any(c.startswith(("army:","cavalry:")) for c in used))
    components=[set(r["components"]) for r in ledger["activations"]]
    check("allthreeactualcomponentsetspairwisedisjoint",not any(components[i]&components[j] for i in range(3) for j in range(i)) and set.union(*components)==set(used))
    check("first6DCsecondCairo1thirduntouchedHarpers2",[len(r["infantry_tokens"]) for r in ledger["activations"]]==[6,1,2] and all(t.startswith("infantry:Washington, DC:") for t in ledger["activations"][0]["infantry_tokens"]) and ledger["activations"][1]["infantry_tokens"]==["infantry:Cairo:1"] and ledger["activations"][2]["infantry_tokens"]==["infantry:Harpers Ferry:1","infantry:Harpers Ferry:2"])
    check("noinfantrylossorcreatedaudittoken",ledger["losses"]==[] and len(ledger["infantry_positions"])==b.total_infantry("USA")==35 and all(v is not None for v in ledger["infantry_positions"].values()))
    check("allfinaltokensmatchactualphysicalSPbyspace",Counter(ledger["infantry_positions"].values())==Counter({n:s.infantry["USA"] for n,s in a.spaces.items() if s.infantry["USA"]}))
    #Hand-built actual pre-slot positions, using only this trace's confirmed
    #no-response/no-loss transitions. These are not calls to the game executor.
    projected=b.clone();projected.objectives["USA"]={"target":choice["objective"],"plays_remaining":2};projected.deck.reserve("USA",84,"EC",kind="normal")
    initial_positions={f"infantry:{n}:{i+1}":n for n,s in sorted(b.spaces.items()) for i in range(s.infantry["USA"])}
    expected_positions=deepcopy(initial_positions);prior_used=set()
    slot_witnesses=[]
    for i,(request,decision) in enumerate(zip(requests,decisions)):
        view=request["view"];l=request["ledger"]
        check(f"slot{i+1} exactselfhashedfreshownview",digest(view)==request["public_view_hash"]==decision["public_view_hash"]==outer["selections"][i]["own_public_view_hash"])
        check(f"slot{i+1} exactledgerhashbounddecision",digest(l)==request["ledger_hash"]==decision["ledger_hash"])
        check(f"slot{i+1} entireviewmatchesindependentactualposition",policy_view(projected,"USA")==view)
        check(f"slot{i+1} nootherhandfutureorderorRNG",not any(k in view for k in ("opponent_hand","hands","deck","seed","dice_rng_state","general_rng_state")) and view["opponent_card_count"]==5 and view["own_hand"]==[c for c in b.hands["USA"] if c!=84])
        check(f"slot{i+1} soleouterreserved84 no subpayment",view["resolving_cards"]==[{"card":84,"side":"USA","use":"EC","kind":"normal"}] and view["strategy_round"]==0 and view["normal_round"]=={"USA":0,"CSA":0})
        check(f"slot{i+1} sameDispatchclocknotadvanced",view["face_up_dispatch"]["id"]=="USA-04" and view["objectives"]["USA"]=={"target":choice["objective"],"plays_remaining":2})
        expected_ledger={**deepcopy(ledger),"slots_used":i,"naval_moves":1 if i==2 else 0,"used_components":sorted(prior_used),"infantry_positions":deepcopy(expected_positions),"activations":deepcopy(ledger["activations"][:i])}
        check(f"slot{i+1} entireledgerexactprefixofresolvedactualmoves",l==expected_ledger)
        activation=ledger["activations"][i]
        check(f"slot{i+1} unusedactualtokensatselectedsource",all(expected_positions[t]==activation["origin"] and t not in prior_used for t in activation["infantry_tokens"]))
        for t,p in activation["infantry_updates"]:expected_positions[t]=p
        prior_used.update(activation["components"])
        if i==0:
            projected.spaces["Washington, DC"].infantry["USA"]-=6;projected.spaces["Wheeling"].infantry["USA"]+=1;projected.spaces["Grafton"].infantry["USA"]+=5
            source=projected.spaces["Washington, DC"]
            for g in ("Burnside","Buell"):
                source.generals.remove(g);projected.spaces["Grafton"].generals.append(g);projected.generals[g]["space"]="Grafton";projected.armies[source.army]["subordinates"].remove(g)
        elif i==1:
            projected.spaces["Cairo"].infantry["USA"]-=1;projected.spaces["Parkersburg"].infantry["USA"]+=1
        else:
            projected.spaces["Harpers Ferry"].infantry["USA"]-=2;projected.spaces["Washington, DC"].infantry["USA"]+=2
        slot_witnesses.append({"slot":i+1,"public_view_hash":request["public_view_hash"],"ledger_hash":request["ledger_hash"],"used_before":len(l["used_components"]),"slots_used_before":l["slots_used"],"naval_moves_before":l["naval_moves"]})
    check("exactdeclarednineSPtransitionallboardfields",all(asdict(s)==asdict(a.spaces[n]) for n,s in projected.spaces.items()))
    check("exactrelocatedgeneralsandArmyrosteronly",projected.generals==a.generals and projected.armies==a.armies and a.armies[a.spaces["Washington, DC"].army]["commander"]=="McDowell")
    check("protectedMcClellanremainingArmy11SPsixgenerals",a.generals["McClellan"]["space"]=="Washington, DC" and a.spaces["Washington, DC"].infantry["USA"]==11 and len(a.spaces["Washington, DC"].generals)==6)
    check("fullphysicalstrengthandallCSAcomponentsconserved",a.total_infantry("USA")==b.total_infantry("USA")==35 and a.total_infantry("CSA")==b.total_infantry("CSA")==27 and a.cavalry==b.cavalry and sum(c["sp"] for c in a.cavalry.values() if c["side"]=="CSA")==1)
    check("noPCstateSWcapitalfortresourceeffects",a.sw==b.sw=={"USA":{"value":103,"direction":"+"},"CSA":{"value":103,"direction":"+"}} and a.state_control==b.state_control and a.border_first_control==b.border_first_control and a.capitals==b.capitals and a.available_forts==b.available_forts and a.destroyed_resources==b.destroyed_resources and a.event_flags==b.event_flags)
    check("WVoccupations4butactualUnionPCstill1",all(a.spaces[n].control=="CSA" for n in ("Wheeling","Grafton","Parkersburg")) and sum(s.control=="USA" for s in a.spaces.values() if s.state=="West Virginia")==1 and all(a.spaces[n].infantry["USA"] for n in ("Charleston, WV","Wheeling","Grafton","Parkersburg")))
    first,naval,third=[x["receipt"]["details"] for x in outer["activations"]]
    check("firstreal8MPdropzeroMPnobonus",first["movement_spent"]==first["movement_allowance"]==8 and first["plan"]["rail_bonus"] is False and first["endpoint"]=="Grafton" and first["formation"]["infantry"]==5 and len(first["steps_executed"])==9)
    check("firstall17actualresponsewindows",[r["window"] for r in first["entries"]]==["activation"]+[w for _ in range(8) for w in ("before_expenditure","entry")] and all(r["details"]["implemented"] is True and not r["details"]["decisions"] for r in first["entries"]))
    check("navalalreadyreservednoadmiralbonusemptyOhiolegallanding",naval["plan"]["campaign_activation"] is True and naval["plan"]["guns_bonus"]==naval["plan"]["assault_bonus"]==0 and naval["plan"]["route"]["running_guns"]==[] and naval["plan"]["route"]["path"]==["Cairo","Paducah","Evansville","Louisville","Cincinnati","Parkersburg"] and naval["endpoint"]=="Parkersburg")
    check("navalactualactivationandlandingresponsesnolossrollbattle",len(naval["responses"])==2 and all(r["implemented"] is True and not r["decisions"] for r in naval["responses"]) and naval["rolls"]==[] and naval["entries"]==[] and naval["formation"]["infantry"]==1)
    check("thirdactual2MPDivisionnofreeOCorcapacity",third["plan"]["activation_use"]=="EC" and third["movement_spent"]==2 and third["movement_allowance"]==5 and third["formation"]["infantry"]==2 and third["endpoint"]=="Washington, DC")
    check("thirdall5actualresponsewindows",[r["window"] for r in third["entries"]]==["activation","before_expenditure","entry","before_expenditure","entry"] and all(r["details"]["implemented"] is True and not r["details"]["decisions"] for r in third["entries"]))
    graph=MapGraph.load();nav=NavalResolver(a,graph);supply=SupplyResolver(a,graph,nav)
    proofs={n:supply.loc("USA",n).to_dict() for n in ("Wheeling","Grafton","Parkersburg","Washington, DC")}
    check("allactualcompletedendpointspositiveLOC",all(p["status"]=="supplied" for p in proofs.values()))
    check("nochildreceiptSWorunexpectedpickups",not any(d["sw_transactions"] for d in (first,naval,third)) and all(x["pickups"]==[] for x in outer["activations"]))
    #Single isolated replay of the recorded adaptive action, never the live save.
    replay=b.clone();selector=RecordedCampaignChoices(row["campaign_decisions"])
    receipt=apply_choice(replay,graph,choice,"play",campaign_selector=selector);selector.assert_exhausted()
    check("independentisolatedrecordedreplaymatchesexactreceipt",receipt==row["receipt"])
    check("independentisolatedreplayexactactualafterstate",replay.canonical_hash()==row["after_state"])
    check("liveprefixbeforeunchangedbyisolatedaudit",b.canonical_hash()==row["before_state"])
    a.validate();check("actualcardboardcomponentinvariants",True)
    check("oneCampaigncardisoneadditionalnormalplaynotfullgame",a.turn==2 and not a.game_over and a.result is None)
    out={"schema":1,"checked_utc":datetime.now(timezone.utc).isoformat(),"pilot_seed":history["seed"],"accepted_actual_index":24,"choice":"USA_005","status":"actual3moveCampaignacceptedandexactisolatedreplayverified","checks_passed":len(checks),"checks":checks,"before_state":b.canonical_hash(),"after_state":a.canonical_hash(),"per_slot_public_ledger_bindings":slot_witnesses,"actual_response_calls":{"Corps":17,"naval":2,"Division":5},"used":{"distinct_infantry":9,"distinct_generals":2,"Army_markers":0,"naval_moves":1,"slots":3},"positive_actual_endpoint_supply":proofs,"physical_result":{"USA_infantry":35,"CSA_infantry":27,"CSA_cavalry_SP":1,"Washington":11,"Wheeling":1,"Grafton":5,"Parkersburg":1,"Cairo":0,"HarpersFerry":0},"hand_identities_written":False,"isolated_replays_in_this_check":1,"new_games_from_replay":0,"completed_games":0,"historical_normal_plays":9,"Summer_normal_plays":{"USA":1,"CSA":0},
         "source_hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ("src/simulation/campaign_live.py","src/simulation/campaign.py","src/simulation/military.py","src/simulation/division_live.py","src/simulation/naval_actions.py","src/simulation/response_policy.py","scripts/operator_campaign_choices.py","scripts/run_operator_pilot.py","docs/FORCE_PROCEDURE.md","docs/DESIGN_SPECIFICATION.md","docs/REACTIONS.md","evidence/pass13/operator_pilot/private_after_023.json","evidence/pass13/operator_pilot/private_after_024.json","evidence/pass13/operator_pilot/USA_005_before_interceptor_correction.json","evidence/pass13/operator_pilot/campaign_024/public_request_01.json","evidence/pass13/operator_pilot/campaign_024/public_request_02.json","evidence/pass13/operator_pilot/campaign_024/public_request_03.json","evidence/pass13/operator_pilot/campaign_024/decision_01.json","evidence/pass13/operator_pilot/campaign_024/decision_02.json","evidence/pass13/operator_pilot/campaign_024/decision_03.json")},
         "checker_correction":"Initial raw Dispatch-state equality compared restored JSON lists with newly prepared tuple RNG serialization. Canonical JSON hashes and all face/draw/discard counters match; no extra Dispatch was drawn.",
         "limits":["Threeactualunopposedmoves; battle/interrupt/cancellation/failedgunsbranchesnotexercisedbythistrace","Recordedownpublicoperatorchoicesarenotanautonomousall-actionsbotplanner","Sourceandbookkeepingacceptanceisnotguaranteedstrategyorbalancedstrength","EarlierexplanationerrorsandbaselineoneSPendpointweaknessremainrecorded","Onecardreplaydoesnotaddanothernormalplayorgamesample"]}
    (ROOT/"evidence/pass15/operator_review_USA005_actual.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"checks_passed":len(checks),"actual_activations":3,"actual_response_calls":24,"exact_isolated_replay":True,"historical_normal_plays":9,"completed_games":0}))


if __name__=="__main__":main()
